import io
import psutil
import platform
import os
from PIL import Image, ImageDraw, ImageFont
from typing import List, Tuple, Type, Optional
from datetime import datetime

from src.plugin_system import (
    BasePlugin,
    register_plugin,
    BaseCommand,
    ComponentInfo,
    ConfigField,
    PythonDependency,
)
from src.common.logger import get_logger

logger = get_logger("computer_status_plugin")


class ComputerStatusCommand(BaseCommand):
    command_name = "computer_status"
    command_description = "获取电脑系统状态信息"
    command_pattern = r"^/?status(?:\s+(?P<type>\w+))?$"

    async def execute(self) -> Tuple[bool, Optional[str], int]:
        status_type = (self.matched_groups.get("type") or "").strip().lower()

        if not status_type or status_type == "all":
            image_base64 = await self._generate_kawaii_status_image()
        elif status_type == "cpu":
            image_base64 = await self._generate_cpu_image()
        elif status_type == "mem" or status_type == "memory":
            image_base64 = await self._generate_memory_image()
        elif status_type == "disk":
            image_base64 = await self._generate_disk_image()
        elif status_type == "net" or status_type == "network":
            image_base64 = await self._generate_network_image()
        elif status_type == "sys" or status_type == "system":
            image_base64 = await self._generate_system_image()
        elif status_type == "time":
            image_base64 = await self._generate_time_image()
        else:
            await self.send_text(f"未知的状态类型: {status_type}\n可用: all, cpu, mem, disk, net, sys, time")
            return True, "参数错误", 2

        await self.send_image(image_base64)
        return True, "状态查询完成", 2

    def _get_resource_path(self, resource_name: str) -> str:
        base_dir = os.path.dirname(os.path.abspath(__file__))
        if "fonts" in resource_name:
            return os.path.join(base_dir, "resources", "fonts", resource_name.split("/")[-1])
        elif "images" in resource_name:
            return os.path.join(base_dir, "resources", "images", resource_name.split("/")[-1])
        return os.path.join(base_dir, "resources", resource_name)

    def _get_font(self, font_path: str, size: int) -> ImageFont.FreeTypeFont:
        try:
            if os.path.exists(font_path):
                return ImageFont.truetype(font_path, size)
        except:
            pass
        try:
            chinese_fonts = ["msyh.ttc", "simhei.ttf", "simsun.ttc"]
            for font_name in chinese_fonts:
                try:
                    return ImageFont.truetype(font_name, size)
                except:
                    continue
        except:
            pass
        return ImageFont.load_default()

    async def _generate_kawaii_status_image(self) -> str:
        bg_img_path = self._get_resource_path("images/background.png")
        adlam_font_path = self._get_resource_path("fonts/ADLaMDisplay-Regular.ttf")
        spicy_font_path = self._get_resource_path("fonts/SpicyRice-Regular.ttf")
        baotu_font_path = self._get_resource_path("fonts/baotu.ttf")
        dingtalk_font_path = self._get_resource_path("fonts/DingTalk-JinBuTi.ttf")

        if os.path.exists(bg_img_path):
            try:
                with Image.open(bg_img_path).convert("RGBA") as base:
                    img = Image.new("RGBA", base.size, (0, 0, 0, 0))

                    cpu_core = psutil.cpu_count(logical=False)
                    cpu_usage = psutil.cpu_percent(interval=0.5)
                    cpu_freq = psutil.cpu_freq()
                    cpu_freq_str = round(cpu_freq.current / 1000, 2) if cpu_freq else 0.0

                    ram_total = round(psutil.virtual_memory().total / (1024 ** 3), 2)
                    ram_usage = round(psutil.virtual_memory().used / (1024 ** 3), 2)

                    swap_total = round(psutil.swap_memory().total / (1024 ** 3), 2)
                    swap_usage = round(psutil.swap_memory().used / (1024 ** 3), 2)

                    disk_total = round(psutil.disk_usage("/").total / (1024 ** 3), 2)
                    disk_usage = round(psutil.disk_usage("/").used / (1024 ** 3), 2)

                    cpu_info = f"{cpu_usage}% - {cpu_freq_str}GHz [{cpu_core if cpu_core else '?'} core]"
                    ram_info = f"{ram_usage} / {ram_total} GB"
                    swap_info = f"{swap_usage} / {swap_total} GB"
                    disk_info = f"{disk_usage} / {disk_total} GB"

                    content = ImageDraw.Draw(img)

                    baotu_fnt = self._get_font(baotu_font_path, 64)
                    spicy_fnt = self._get_font(spicy_font_path, 38)
                    adlam_fnt = self._get_font(adlam_font_path, 36)
                    dingtalk_fnt = self._get_font(dingtalk_font_path, 38)

                    nickname = platform.node()
                    content.text((103, 581), nickname, font=baotu_fnt, fill=(98, 88, 164))
                    content.text((251, 772), cpu_info, font=spicy_fnt, fill=(108, 122, 137))
                    content.text((251, 927), ram_info, font=spicy_fnt, fill=(103, 148, 88))
                    content.text((251, 1081), swap_info, font=spicy_fnt, fill=(167, 125, 85))
                    content.text((251, 1235), disk_info, font=spicy_fnt, fill=(186, 104, 119))

                    cpu_color = (108, 122, 137)
                    ram_color = (103, 148, 88)
                    swap_color = (167, 125, 85)
                    disk_color = (186, 104, 119)

                    content.arc(
                        (103, 724, 217, 838),
                        start=-90,
                        end=(cpu_usage * 3.6 - 90),
                        width=115,
                        fill=cpu_color,
                    )
                    content.arc(
                        (103, 878, 217, 992),
                        start=-90,
                        end=(ram_usage / ram_total * 360 - 90),
                        width=115,
                        fill=ram_color,
                    )
                    if swap_total > 0:
                        content.arc(
                            (103, 1032, 217, 1146),
                            start=-90,
                            end=(swap_usage / swap_total * 360 - 90),
                            width=115,
                            fill=swap_color,
                        )
                    content.arc(
                        (103, 1186, 217, 1300),
                        start=-90,
                        end=(disk_usage / disk_total * 360 - 90),
                        width=115,
                        fill=disk_color,
                    )

                    content.ellipse((108, 729, 212, 833), width=105, fill=(0, 0, 0, 0))
                    content.ellipse((108, 883, 212, 987), width=105, fill=(0, 0, 0, 0))
                    content.ellipse((108, 1037, 212, 1141), width=105, fill=(0, 0, 0, 0))
                    content.ellipse((108, 1192, 212, 1295), width=105, fill=(0, 0, 0, 0))

                    try:
                        processor = platform.processor()
                    except:
                        processor = "N/A"
                    system_str = f"{platform.system()} {platform.release()}"
                    plugin_version = "1.0.0"

                    content.text(
                        (352, 1378),
                        processor[:28],
                        font=adlam_fnt,
                        fill=(110, 110, 110),
                    )
                    content.text(
                        (352, 1431),
                        system_str,
                        font=adlam_fnt,
                        fill=(110, 110, 110),
                    )
                    content.text(
                        (352, 1484),
                        f"MaiBot x Plugin {plugin_version}",
                        font=adlam_fnt,
                        fill=(110, 110, 110),
                    )
                    content.text(
                        (352, 1537),
                        f"MaiBot Running",
                        font=adlam_fnt,
                        fill=(110, 110, 110),
                    )

                    boot_time = datetime.fromtimestamp(psutil.boot_time())
                    uptime = datetime.now() - boot_time
                    days = uptime.days
                    hours, remainder = divmod(uptime.seconds, 3600)
                    minutes, _ = divmod(remainder, 60)
                    uptime_str = f"{days}d {hours}h {minutes}m"

                    content.text(
                        (957, 1703),
                        uptime_str,
                        font=dingtalk_fnt,
                        fill=(110, 110, 110),
                        anchor="ra",
                    )

                    out = Image.alpha_composite(base, img)

                    buffer = io.BytesIO()
                    out.save(buffer, format='PNG')
                    buffer.seek(0)
                    import base64
                    return base64.b64encode(buffer.getvalue()).decode('utf-8')

            except Exception as e:
                logger.error(f"绘制kawaii风格图片失败: {e}")
                return await self._generate_fallback_image()
        else:
            return await self._generate_fallback_image()

    async def _generate_cpu_image(self) -> str:
        width = 1200
        height = 600

        image = Image.new('RGB', (width, height), (248, 248, 248))
        draw = ImageDraw.Draw(image)

        for y in range(height):
            ratio = y / height
            r = int(240 + (255 - 240) * ratio)
            g = int(235 + (255 - 235) * ratio)
            b = int(250 + (255 - 250) * ratio)
            draw.line([(0, y), (width, y)], fill=(r, g, b))

        spicy_fnt = self._get_font("msyh.ttc", 38)
        adlam_fnt = self._get_font("msyh.ttc", 36)

        cpu_core = psutil.cpu_count(logical=False)
        cpu_usage = psutil.cpu_percent(interval=0.5)
        cpu_freq = psutil.cpu_freq()
        cpu_freq_str = round(cpu_freq.current / 1000, 2) if cpu_freq else 0.0

        nickname = platform.node()
        draw.rounded_rectangle([40, 80, width - 40, 180], 20, fill=(235, 230, 255))
        draw.text((70, 110), nickname, font=self._get_font("msyh.ttc", 64), fill=(98, 88, 164))

        cpu_info = f"{cpu_usage}% - {cpu_freq_str}GHz [{cpu_core if cpu_core else '?'} core]"
        draw.rounded_rectangle([40, 260, width - 40, 340], 20, fill=(220, 230, 240))
        draw.text((70, 290), cpu_info, font=spicy_fnt, fill=(108, 122, 137))

        draw.text((70, 400), platform.processor()[:32], font=adlam_fnt, fill=(110, 110, 110))

        boot_time = datetime.fromtimestamp(psutil.boot_time())
        uptime = datetime.now() - boot_time
        days = uptime.days
        hours, remainder = divmod(uptime.seconds, 3600)
        minutes, _ = divmod(remainder, 60)
        uptime_str = f"{days}d {hours}h {minutes}m"
        draw.text((width - 70, height - 50), uptime_str, font=self._get_font("msyh.ttc", 38), fill=(110, 110, 110), anchor="ra")

        buffer = io.BytesIO()
        image.save(buffer, format='PNG')
        buffer.seek(0)
        import base64
        return base64.b64encode(buffer.getvalue()).decode('utf-8')

    async def _generate_memory_image(self) -> str:
        width = 1200
        height = 500

        image = Image.new('RGB', (width, height), (248, 248, 248))
        draw = ImageDraw.Draw(image)

        for y in range(height):
            ratio = y / height
            r = int(240 + (255 - 240) * ratio)
            g = int(235 + (255 - 235) * ratio)
            b = int(250 + (255 - 250) * ratio)
            draw.line([(0, y), (width, y)], fill=(r, g, b))

        spicy_fnt = self._get_font("msyh.ttc", 38)

        nickname = platform.node()
        draw.rounded_rectangle([40, 80, width - 40, 180], 20, fill=(235, 230, 255))
        draw.text((70, 110), nickname, font=self._get_font("msyh.ttc", 64), fill=(98, 88, 164))

        ram_total = round(psutil.virtual_memory().total / (1024 ** 3), 2)
        ram_usage = round(psutil.virtual_memory().used / (1024 ** 3), 2)
        ram_info = f"{ram_usage} / {ram_total} GB"
        draw.rounded_rectangle([40, 260, width - 40, 340], 20, fill=(225, 240, 225))
        draw.text((70, 290), ram_info, font=spicy_fnt, fill=(103, 148, 88))

        swap_total = round(psutil.swap_memory().total / (1024 ** 3), 2)
        swap_usage = round(psutil.swap_memory().used / (1024 ** 3), 2)
        swap_info = f"{swap_usage} / {swap_total} GB"
        draw.rounded_rectangle([40, 380, width - 40, 460], 20, fill=(245, 235, 225))
        draw.text((70, 410), swap_info, font=spicy_fnt, fill=(167, 125, 85))

        buffer = io.BytesIO()
        image.save(buffer, format='PNG')
        buffer.seek(0)
        import base64
        return base64.b64encode(buffer.getvalue()).decode('utf-8')

    async def _generate_disk_image(self) -> str:
        width = 1200
        height = 400

        image = Image.new('RGB', (width, height), (248, 248, 248))
        draw = ImageDraw.Draw(image)

        for y in range(height):
            ratio = y / height
            r = int(240 + (255 - 240) * ratio)
            g = int(235 + (255 - 235) * ratio)
            b = int(250 + (255 - 250) * ratio)
            draw.line([(0, y), (width, y)], fill=(r, g, b))

        spicy_fnt = self._get_font("msyh.ttc", 38)

        nickname = platform.node()
        draw.rounded_rectangle([40, 80, width - 40, 180], 20, fill=(235, 230, 255))
        draw.text((70, 110), nickname, font=self._get_font("msyh.ttc", 64), fill=(98, 88, 164))

        disk_total = round(psutil.disk_usage("/").total / (1024 ** 3), 2)
        disk_usage = round(psutil.disk_usage("/").used / (1024 ** 3), 2)
        disk_info = f"{disk_usage} / {disk_total} GB"
        draw.rounded_rectangle([40, 260, width - 40, 340], 20, fill=(250, 235, 238))
        draw.text((70, 290), disk_info, font=spicy_fnt, fill=(186, 104, 119))

        buffer = io.BytesIO()
        image.save(buffer, format='PNG')
        buffer.seek(0)
        import base64
        return base64.b64encode(buffer.getvalue()).decode('utf-8')

    async def _generate_network_image(self) -> str:
        width = 1200
        height = 400

        image = Image.new('RGB', (width, height), (248, 248, 248))
        draw = ImageDraw.Draw(image)

        for y in range(height):
            ratio = y / height
            r = int(240 + (255 - 240) * ratio)
            g = int(235 + (255 - 235) * ratio)
            b = int(250 + (255 - 250) * ratio)
            draw.line([(0, y), (width, y)], fill=(r, g, b))

        spicy_fnt = self._get_font("msyh.ttc", 38)

        nickname = platform.node()
        draw.rounded_rectangle([40, 80, width - 40, 180], 20, fill=(235, 230, 255))
        draw.text((70, 110), nickname, font=self._get_font("msyh.ttc", 64), fill=(98, 88, 164))

        net_io = psutil.net_io_counters()
        sent = self._format_bytes(net_io.bytes_sent)
        recv = self._format_bytes(net_io.bytes_recv)
        draw.rounded_rectangle([40, 260, width - 40, 340], 20, fill=(225, 240, 240))
        draw.text((70, 290), f"发送: {sent}  |  接收: {recv}", font=spicy_fnt, fill=(88, 140, 160))

        buffer = io.BytesIO()
        image.save(buffer, format='PNG')
        buffer.seek(0)
        import base64
        return base64.b64encode(buffer.getvalue()).decode('utf-8')

    async def _generate_system_image(self) -> str:
        width = 1200
        height = 400

        image = Image.new('RGB', (width, height), (248, 248, 248))
        draw = ImageDraw.Draw(image)

        for y in range(height):
            ratio = y / height
            r = int(240 + (255 - 240) * ratio)
            g = int(235 + (255 - 235) * ratio)
            b = int(250 + (255 - 250) * ratio)
            draw.line([(0, y), (width, y)], fill=(r, g, b))

        adlam_fnt = self._get_font("msyh.ttc", 36)

        nickname = platform.node()
        draw.rounded_rectangle([40, 80, width - 40, 180], 20, fill=(235, 230, 255))
        draw.text((70, 110), nickname, font=self._get_font("msyh.ttc", 64), fill=(98, 88, 164))

        uname = platform.uname()
        draw.text((70, 260), platform.processor()[:32], font=adlam_fnt, fill=(110, 110, 110))
        draw.text((70, 313), f"{uname.system} {uname.release}", font=adlam_fnt, fill=(110, 110, 110))
        draw.text((70, 366), "MaiBot Running", font=adlam_fnt, fill=(110, 110, 110))

        buffer = io.BytesIO()
        image.save(buffer, format='PNG')
        buffer.seek(0)
        import base64
        return base64.b64encode(buffer.getvalue()).decode('utf-8')

    async def _generate_time_image(self) -> str:
        width = 1200
        height = 400

        image = Image.new('RGB', (width, height), (248, 248, 248))
        draw = ImageDraw.Draw(image)

        for y in range(height):
            ratio = y / height
            r = int(240 + (255 - 240) * ratio)
            g = int(235 + (255 - 235) * ratio)
            b = int(250 + (255 - 250) * ratio)
            draw.line([(0, y), (width, y)], fill=(r, g, b))

        now = datetime.now()

        nickname = platform.node()
        draw.rounded_rectangle([40, 80, width - 40, 180], 20, fill=(235, 230, 255))
        draw.text((70, 110), nickname, font=self._get_font("msyh.ttc", 64), fill=(98, 88, 164))

        draw.rounded_rectangle([40, 260, width - 40, 340], 20, fill=(250, 250, 255))
        draw.text((width // 2, 280), now.strftime('%Y-%m-%d %H:%M:%S'), font=self._get_font("msyh.ttc", 48), fill=(70, 70, 130), anchor="mm")

        buffer = io.BytesIO()
        image.save(buffer, format='PNG')
        buffer.seek(0)
        import base64
        return base64.b64encode(buffer.getvalue()).decode('utf-8')

    async def _generate_fallback_image(self) -> str:
        width = 1200
        height = 1800

        image = Image.new('RGB', (width, height), (248, 248, 248))
        draw = ImageDraw.Draw(image)

        for y in range(height):
            ratio = y / height
            r = int(240 + (255 - 240) * ratio)
            g = int(235 + (255 - 235) * ratio)
            b = int(250 + (255 - 250) * ratio)
            draw.line([(0, y), (width, y)], fill=(r, g, b))

        baotu_fnt = self._get_font("msyh.ttc", 64)
        spicy_fnt = self._get_font("msyh.ttc", 38)
        adlam_fnt = self._get_font("msyh.ttc", 36)
        dingtalk_fnt = self._get_font("msyh.ttc", 38)

        cpu_core = psutil.cpu_count(logical=False)
        cpu_usage = psutil.cpu_percent(interval=0.5)
        cpu_freq = psutil.cpu_freq()
        cpu_freq_str = round(cpu_freq.current / 1000, 2) if cpu_freq else 0.0

        ram_total = round(psutil.virtual_memory().total / (1024 ** 3), 2)
        ram_usage = round(psutil.virtual_memory().used / (1024 ** 3), 2)

        swap_total = round(psutil.swap_memory().total / (1024 ** 3), 2)
        swap_usage = round(psutil.swap_memory().used / (1024 ** 3), 2)

        disk_total = round(psutil.disk_usage("/").total / (1024 ** 3), 2)
        disk_usage = round(psutil.disk_usage("/").used / (1024 ** 3), 2)

        nickname = platform.node()
        draw.rounded_rectangle([40, 550, width - 40, 650], 20, fill=(235, 230, 255))
        draw.text((70, 580), nickname, font=baotu_fnt, fill=(98, 88, 164))

        cpu_info = f"{cpu_usage}% - {cpu_freq_str}GHz [{cpu_core if cpu_core else '?'} core]"
        draw.rounded_rectangle([40, 740, width - 40, 820], 20, fill=(220, 230, 240))
        draw.text((70, 770), cpu_info, font=spicy_fnt, fill=(108, 122, 137))

        ram_info = f"{ram_usage} / {ram_total} GB"
        draw.rounded_rectangle([40, 895, width - 40, 975], 20, fill=(225, 240, 225))
        draw.text((70, 925), ram_info, font=spicy_fnt, fill=(103, 148, 88))

        swap_info = f"{swap_usage} / {swap_total} GB"
        draw.rounded_rectangle([40, 1050, width - 40, 1130], 20, fill=(245, 235, 225))
        draw.text((70, 1080), swap_info, font=spicy_fnt, fill=(167, 125, 85))

        disk_info = f"{disk_usage} / {disk_total} GB"
        draw.rounded_rectangle([40, 1205, width - 40, 1285], 20, fill=(250, 235, 238))
        draw.text((70, 1235), disk_info, font=spicy_fnt, fill=(186, 104, 119))

        try:
            processor = platform.processor()
        except:
            processor = "N/A"
        system_str = f"{platform.system()} {platform.release()}"

        draw.text((70, 1340), processor[:32], font=adlam_fnt, fill=(110, 110, 110))
        draw.text((70, 1393), system_str, font=adlam_fnt, fill=(110, 110, 110))
        draw.text((70, 1446), "MaiBot x Plugin 1.0.0", font=adlam_fnt, fill=(110, 110, 110))
        draw.text((70, 1499), "MaiBot Running", font=adlam_fnt, fill=(110, 110, 110))

        boot_time = datetime.fromtimestamp(psutil.boot_time())
        uptime = datetime.now() - boot_time
        days = uptime.days
        hours, remainder = divmod(uptime.seconds, 3600)
        minutes, _ = divmod(remainder, 60)
        uptime_str = f"{days}d {hours}h {minutes}m"
        draw.text((width - 70, 1665), uptime_str, font=dingtalk_fnt, fill=(110, 110, 110), anchor="ra")

        buffer = io.BytesIO()
        image.save(buffer, format='PNG')
        buffer.seek(0)
        import base64
        return base64.b64encode(buffer.getvalue()).decode('utf-8')

    def _format_bytes(self, bytes_val: int) -> str:
        for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
            if bytes_val < 1024.0:
                return f"{bytes_val:.1f} {unit}"
            bytes_val /= 1024.0
        return f"{bytes_val:.1f} PB"


@register_plugin
class ComputerStatusPlugin(BasePlugin):
    plugin_name: str = "computer_status_plugin"
    enable_plugin: bool = True

    @property
    def dependencies(self) -> List[str]:
        return []

    @property
    def python_dependencies(self) -> List[PythonDependency]:
        return [PythonDependency(package_name="psutil"), PythonDependency(package_name="Pillow")]

    @property
    def config_file_name(self) -> str:
        return "config.toml"

    config_schema: dict = {
        "plugin": {
            "name": ConfigField(type=str, default="computer_status_plugin", description="插件名称", disabled=True),
            "version": ConfigField(type=str, default="1.0.0", description="插件版本", disabled=True),
            "enabled": ConfigField(type=bool, default=True, description="是否启用插件", label="启用插件"),
        },
        "settings": {
            "default_status_type": ConfigField(
                type=str,
                default="all",
                description="默认查询类型: all, cpu, mem, disk, net, sys, time",
                label="默认状态类型"
            ),
        },
    }

    config_section_descriptions = {
        "plugin": "插件基本信息",
        "settings": "插件设置",
    }

    def get_plugin_components(self) -> List[Tuple[ComponentInfo, Type]]:
        return [
            (ComputerStatusCommand.get_command_info(), ComputerStatusCommand),
        ]
