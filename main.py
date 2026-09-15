import asyncio
import base64
import json
from datetime import datetime

from astrbot.api import AstrBotConfig, logger
from astrbot.api.event import MessageChain, filter, AstrMessageEvent
from astrbot.api.star import Context, Star, StarTools, register

from .lib.event import get_event_notice, update_event_data
from .lib.event_story import update_event_stories
from .lib.gacha import get_gacha_notice, update_gacha_data
from .lib.game_character import update_game_characters
from .lib.music import get_music_notice, update_music_data
from .lib.release_condition import update_release_conditions
from .lib.stamps import get_stamp_notice, update_stamp_data
from .lib.version import SekaiDbVersion, get_version_remote
from .lib.world_bloom import get_world_bloom_daily, get_world_bloom_notice, rebuild_schedule
from .utils import close_client, set_base_url, set_data_dir, set_proxy

PLUGIN_NAME = "astrbot_plugin_prsk_helper"
CONFIG_FILE = "prsk_config.json"


async def _empty_list() -> list:
    return []


@register(PLUGIN_NAME, "xbb", "PJSK（世界计划）资讯推送插件，支持活动/卡池/乐曲/贴纸提醒", "1.0.0")
class PrskHelper(Star):
    def __init__(self, context: Context, config: AstrBotConfig):
        super().__init__(context)
        self.config = config
        self.data_dir = StarTools.get_data_dir(PLUGIN_NAME)
        set_data_dir(self.data_dir)
        self._scheduler_task: asyncio.Task | None = None
        self._config_cache: dict = {}

    async def initialize(self):
        base_url = self.config.get("base_url", "https://sekai-world.github.io/sekai-master-db-diff")
        set_base_url(base_url)
        proxy = self.config.get("proxy", "")
        if proxy:
            set_proxy(proxy)
        self._load_config()
        self._scheduler_task = asyncio.create_task(self._scheduler_loop())
        logger.info(f"PJSK 插件已初始化，数据目录: {self.data_dir}, API: {base_url}")

    async def terminate(self):
        if self._scheduler_task:
            self._scheduler_task.cancel()
            try:
                await self._scheduler_task
            except asyncio.CancelledError:
                pass
        await close_client()
        logger.info("PJSK 插件已卸载")

    def _load_config(self) -> None:
        config_path = self.data_dir / CONFIG_FILE
        if config_path.exists():
            with open(config_path, "r", encoding="utf-8") as f:
                self._config_cache = json.load(f)
        else:
            self._config_cache = {}

    def _save_config(self) -> None:
        config_path = self.data_dir / CONFIG_FILE
        with open(config_path, "w", encoding="utf-8") as f:
            json.dump(self._config_cache, f, ensure_ascii=False)

    def _get_subscribed_groups(self) -> list[str]:
        return self._config_cache.get("groups", [])

    def _add_group(self, group_id: str) -> None:
        groups: list[str] = self._config_cache.get("groups", [])
        if group_id not in groups:
            groups.append(group_id)
            self._config_cache["groups"] = groups
            self._save_config()

    def _remove_group(self, group_id: str) -> None:
        groups: list[str] = self._config_cache.get("groups", [])
        if group_id in groups:
            groups.remove(group_id)
            self._config_cache["groups"] = groups
            self._save_config()

    def _get_version(self) -> dict:
        return self._config_cache.get("sekai_version", {})

    def _set_version(self, version: dict) -> None:
        self._config_cache["sekai_version"] = version
        self._save_config()

    async def _check_version_update(self) -> bool:
        try:
            new_version = await get_version_remote()
            old_version_dict = self._get_version()
            old_version = SekaiDbVersion.from_json(old_version_dict) if old_version_dict else None

            logger.debug(f"旧版本: {old_version}, 新版本: {new_version}")
            if old_version is None or new_version > old_version:
                self._set_version(new_version.to_dict())
                return True
        except Exception as e:
            logger.error(f"版本检查失败: {e}")
        return False

    async def _update_all_data(self):
        try:
            await asyncio.gather(
                update_event_data(),
                update_event_stories(),
                update_gacha_data(),
                update_game_characters(),
                update_music_data(),
                update_release_conditions(),
                update_stamp_data(),
            )
            await rebuild_schedule()
        except Exception as e:
            logger.error(f"数据更新失败: {e}")

    async def _collect_notices(self, force_daily: bool = False) -> MessageChain | None:
        try:
            now = datetime.now()
            is_daily_time = (now.hour == 12 and now.minute == 0) or (now.hour == 18 and now.minute == 0)
            include_daily = force_daily or is_daily_time

            results = await asyncio.gather(
                get_event_notice(force_daily),
                get_gacha_notice(force_daily),
                get_music_notice(),
                get_stamp_notice(),
                get_world_bloom_notice(),
                get_world_bloom_daily() if include_daily else _empty_list(),
            )
        except Exception as e:
            logger.error(f"获取通知失败: {e}")
            return None

        event_texts, gacha_texts, music_texts, stamp_items, bloom_texts, bloom_daily_texts = results

        chain = MessageChain()
        has_content = False

        for text in event_texts:
            chain.message(text + "\n")
            has_content = True

        for text in gacha_texts:
            chain.message(text + "\n")
            has_content = True

        for text in music_texts:
            chain.message(text + "\n")
            has_content = True

        for item in stamp_items:
            if item["type"] == "text":
                chain.message(item["data"])
            elif item["type"] == "image_bytes":
                b64_str = base64.b64encode(item["data"]).decode()
                chain.base64_image(b64_str)
            has_content = True

        for text in bloom_texts:
            chain.message(text + "\n")
            has_content = True

        for text in bloom_daily_texts:
            chain.message(text + "\n")
            has_content = True

        if has_content:
            chain.squash_plain()
            for comp in chain.chain:
                comp_text = getattr(comp, "text", None)
                if comp_text is not None:
                    comp.text = comp_text.strip()
                    break

        return chain if has_content else None

    async def _do_push(self, force_daily: bool = False) -> dict:
        """执行一次完整的定时推送流程，返回执行结果摘要。"""
        result = {"version_updated": False, "has_notice": False, "groups_notified": 0, "errors": 0}

        db_updated = await self._check_version_update()
        if db_updated:
            await self._update_all_data()
            result["version_updated"] = True

        msg_chain = await self._collect_notices(force_daily=force_daily)
        if msg_chain is None:
            return result

        result["has_notice"] = True
        groups = self._get_subscribed_groups()
        for unified_origin in groups:
            try:
                await StarTools.send_message(unified_origin, msg_chain)
                result["groups_notified"] += 1
            except Exception as e:
                logger.error(f"向群组发送消息失败: {e}")
                result["errors"] += 1

        return result

    async def _scheduler_loop(self):
        await asyncio.sleep(5)
        while True:
            try:
                now = datetime.now()
                if now.minute % 10 == 0:
                    await self._do_push()
            except Exception as e:
                logger.error(f"调度循环异常: {e}")

            await asyncio.sleep(60)

    # ========== 指令组: /prsk ==========

    @filter.command_group("prsk")
    def prsk(self):
        """PJSK（世界计划）资讯推送插件"""
        pass

    @prsk.command("subscribe")
    async def cmd_subscribe(self, event: AstrMessageEvent):
        """订阅当前会话的 PJSK 更新推送（支持群聊和私聊）"""
        unified_origin = event.unified_msg_origin
        if not unified_origin:
            yield event.plain_result("无法获取当前会话信息，请重试。")
            return

        # 判断会话类型
        group_id = event.message_obj.group_id if event.message_obj else ""
        is_group = bool(group_id)
        chat_type = "本群" if is_group else "私聊"

        subscribers = self._get_subscribed_groups()
        if unified_origin in subscribers:
            yield event.plain_result(f"{chat_type}已订阅 PJSK 更新。")
            return

        self._add_group(unified_origin)
        yield event.plain_result(f"已在{chat_type}订阅 PJSK 更新信息。")

    @prsk.command("unsubscribe")
    async def cmd_unsubscribe(self, event: AstrMessageEvent):
        """取消当前会话的 PJSK 更新推送（支持群聊和私聊）"""
        unified_origin = event.unified_msg_origin
        if not unified_origin:
            yield event.plain_result("无法获取当前会话信息，请重试。")
            return

        group_id = event.message_obj.group_id if event.message_obj else ""
        is_group = bool(group_id)
        chat_type = "本群" if is_group else "私聊"

        subscribers = self._get_subscribed_groups()
        if unified_origin not in subscribers:
            yield event.plain_result(f"{chat_type}尚未订阅 PJSK 更新。")
            return

        self._remove_group(unified_origin)
        yield event.plain_result(f"已在{chat_type}取消订阅 PJSK 更新信息。")

    @prsk.command("fetch")
    @filter.permission_type(filter.PermissionType.ADMIN)
    async def cmd_fetch(self, event: AstrMessageEvent):
        """强制从数据源重新拉取全部数据"""
        yield event.plain_result("正在从数据源拉取全部数据...")
        try:
            await self._update_all_data()
            yield event.plain_result("全部数据拉取完成。")
        except Exception as e:
            logger.error(f"强制拉取数据失败: {e}")
            yield event.plain_result(f"数据拉取出错: {e}")

    @prsk.command("check")
    @filter.permission_type(filter.PermissionType.ADMIN)
    async def cmd_check(self, event: AstrMessageEvent):
        """手动触发一次 PJSK 资讯检查（仅当前会话可见）"""
        yield event.plain_result("正在检查 PJSK 最新资讯...")

        db_updated = await self._check_version_update()
        if db_updated:
            await self._update_all_data()

        msg_chain = await self._collect_notices(force_daily=True)
        if msg_chain is None:
            yield event.plain_result("当前没有新的 PJSK 资讯。")
        else:
            yield event.chain_result(msg_chain.chain)

    @prsk.command("push")
    @filter.permission_type(filter.PermissionType.ADMIN)
    async def cmd_push(self, event: AstrMessageEvent):
        """手动执行一次定时推送，向所有已订阅会话发送通知"""
        subscribers = self._get_subscribed_groups()
        if not subscribers:
            yield event.plain_result("当前没有已订阅的会话，请先使用 /prsk subscribe 订阅。")
            return

        yield event.plain_result(f"正在向 {len(subscribers)} 个已订阅会话推送...")

        result = await self._do_push()

        lines = ["推送执行完毕："]
        lines.append(f"数据更新: {'是' if result['version_updated'] else '否（已是最新）'}")
        lines.append(f"通知内容: {'有' if result['has_notice'] else '无（当前无新资讯）'}")
        lines.append(f"成功推送: {result['groups_notified']} 个会话")
        if result["errors"]:
            lines.append(f"推送失败: {result['errors']} 个会话")

        yield event.plain_result("\n".join(lines))

    @prsk.command("push-schedule")
    @filter.permission_type(filter.PermissionType.ADMIN)
    async def cmd_push_schedule(self, event: AstrMessageEvent):
        """向所有已订阅会话推送当前活动/卡池完整资讯（等同 12:00/18:00 定点推送）"""
        subscribers = self._get_subscribed_groups()
        if not subscribers:
            yield event.plain_result("当前没有已订阅的会话，请先使用 /prsk subscribe 订阅。")
            return

        yield event.plain_result(f"正在向 {len(subscribers)} 个已订阅会话推送完整资讯...")

        result = await self._do_push(force_daily=True)

        lines = ["推送执行完毕："]
        lines.append(f"数据更新: {'是' if result['version_updated'] else '否（已是最新）'}")
        lines.append(f"通知内容: {'有' if result['has_notice'] else '无（当前无新资讯）'}")
        lines.append(f"成功推送: {result['groups_notified']} 个会话")
        if result["errors"]:
            lines.append(f"推送失败: {result['errors']} 个会话")

        yield event.plain_result("\n".join(lines))

    @prsk.command("status")
    async def cmd_status(self, event: AstrMessageEvent):
        """查看当前会话的订阅状态"""
        unified_origin = event.unified_msg_origin
        subscribers = self._get_subscribed_groups()
        is_subscribed = unified_origin in subscribers

        version = self._get_version()
        version_str = f"{version.get('appVersion', '未知')}" if version else "未获取"

        msg = (
            f"PJSK 插件状态\n"
            f"订阅状态: {'已订阅' if is_subscribed else '未订阅'}\n"
            f"数据版本: {version_str}\n"
            f"已订阅会话数: {len(subscribers)}\n"
        )
        yield event.plain_result(msg)
