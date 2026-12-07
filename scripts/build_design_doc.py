"""生成 docs/DESIGN.docx：架构图、流程图用 Pillow 绘制，文档用 python-docx 组装。

运行：python scripts/build_design_doc.py  （在仓库根目录）
"""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "docs" / "assets"
ASSETS.mkdir(parents=True, exist_ok=True)

FONT_CANDIDATES = [
    Path("C:/Windows/Fonts/msyh.ttc"),
    Path("C:/Windows/Fonts/simhei.ttf"),
    Path("C:/Windows/Fonts/simsun.ttc"),
]

INK = "#1F2933"
MUTED = "#52606D"
ACCENT = "#1F6FEB"
CORE_FILL = "#EEF3FB"
API_FILL = "#E8F5E9"
SERVICE_FILL = "#FFF4E5"
DATA_FILL = "#F3E8FF"
ERROR_FILL = "#FDECEA"
ERROR_INK = "#B3261E"
PLUGIN_INK = "#7B61FF"


def font(size):
    for candidate in FONT_CANDIDATES:
        if candidate.exists():
            return ImageFont.truetype(str(candidate), size)
    return ImageFont.load_default()


def box(draw, rect, title, subtitle=None, fill="#FFFFFF", outline=INK, title_size=26, sub_size=18, ink=INK):
    x1, y1, x2, y2 = rect
    draw.rounded_rectangle(rect, radius=14, fill=fill, outline=outline, width=3)
    cx = (x1 + x2) / 2
    if subtitle:
        draw.text((cx, y1 + (y2 - y1) * 0.36), title, font=font(title_size), fill=ink, anchor="mm")
        draw.text((cx, y1 + (y2 - y1) * 0.72), subtitle, font=font(sub_size), fill=MUTED, anchor="mm")
    else:
        draw.text((cx, (y1 + y2) / 2), title, font=font(title_size), fill=ink, anchor="mm")


def arrow(draw, start, end, color=ACCENT, width=3, dashed=False, head=True):
    x1, y1 = start
    x2, y2 = end
    if dashed:
        steps = 20
        for index in range(0, steps, 2):
            draw.line(
                [
                    (x1 + (x2 - x1) * index / steps, y1 + (y2 - y1) * index / steps),
                    (x1 + (x2 - x1) * (index + 1) / steps, y1 + (y2 - y1) * (index + 1) / steps),
                ],
                fill=color,
                width=width,
            )
    else:
        draw.line([start, end], fill=color, width=width)

    if head:
        import math

        angle = math.atan2(y2 - y1, x2 - x1)
        length = 16
        left = (x2 - length * math.cos(angle - 0.4), y2 - length * math.sin(angle - 0.4))
        right = (x2 - length * math.cos(angle + 0.4), y2 - length * math.sin(angle + 0.4))
        draw.polygon([end, left, right], fill=color)


def label(draw, position, text, color=MUTED, size=18, anchor="mm"):
    draw.text(position, text, font=font(size), fill=color, anchor=anchor)


def diamond(draw, center, width, height, text, size=21):
    cx, cy = center
    points = [
        (cx, cy - height / 2),
        (cx + width / 2, cy),
        (cx, cy + height / 2),
        (cx - width / 2, cy),
    ]
    draw.polygon(points, fill="#FFFFFF", outline=INK)
    draw.line(points + [points[0]], fill=INK, width=3)
    draw.multiline_text((cx, cy), text, font=font(size), fill=INK, anchor="mm", align="center", spacing=6)


def build_architecture():
    width, height = 1700, 1010
    image = Image.new("RGB", (width, height), "white")
    draw = ImageDraw.Draw(image)

    box(draw, (600, 24, 1100, 104), "用户（学生 / 教职工）", "命令行查看目录、输入查询条件、阅读结果")

    draw.rounded_rectangle((60, 160, 1640, 560), radius=18, fill=CORE_FILL, outline="#8FA6C9", width=3)
    draw.text((84, 176), "campus-core（核心模块）", font=font(24), fill=INK)

    arrow(draw, (850, 104), (850, 160))
    label(draw, (860, 132), "统一输入 / 输出", anchor="lm")

    columns = [(100, 430), (470, 800), (840, 1170), (1210, 1540)]
    labels1 = [
        ("Main", "解析参数 / 装配组件"),
        ("CommandLineApp", "菜单与参数交互"),
        ("ResultPrinter", "统一结果渲染"),
        ("PluginConfig", "读取启禁用配置"),
    ]
    for (x1, x2), (title, subtitle) in zip(columns, labels1):
        box(draw, (x1, 250, x2, 340), title, subtitle, title_size=24, sub_size=17)

    wide = [(140, 560), (620, 1040), (1100, 1520)]
    labels2 = [
        ("ServiceRegistry", "注册 / 查找 / 注销，拒绝重复 ID 与不兼容主版本"),
        ("ServiceDispatcher", "按 ID 调度，统一错误映射与结果契约校验"),
        ("PluginLoader", "扫描 JAR、ServiceLoader 发现、逐 JAR 故障隔离"),
    ]
    for (x1, x2), (title, subtitle) in zip(wide, labels2):
        box(draw, (x1, 400, x2, 510), title, subtitle, title_size=22, sub_size=15)

    arrow(draw, (150, 340), (150, 400))
    arrow(draw, (700, 340), (700, 400))
    arrow(draw, (1020, 340), (1020, 400))

    box(
        draw,
        (140, 620, 1300, 706),
        "campus-api（公共契约）",
        "CampusService · ServiceMetadata · QueryParameter · QueryRequest\nQueryResult · ResultItem · ErrorInfo · ErrorCode",
        fill=API_FILL,
        title_size=24,
        sub_size=15,
    )
    arrow(draw, (850, 560), (850, 620))
    label(draw, (860, 590), "只依赖公开 API", anchor="lm")

    services = [
        ("公告查询（内置）", "announcement_query"),
        ("课程插件", "course_query"),
        ("图书插件", "library_query"),
        ("食堂插件", "canteen_query"),
        ("活动插件", "activity_query"),
    ]
    left, right = 60, 1640
    gap = 22
    each = (right - left - gap * 4) / 5
    for index, (title, sid) in enumerate(services):
        x1 = left + index * (each + gap)
        box(draw, (x1, 760, x1 + each, 862), title, sid, fill=SERVICE_FILL, title_size=21, sub_size=16)

    arrow(draw, (600, 706), (600, 760))
    label(draw, (610, 733), "实现", anchor="lm")

    arrow(draw, (1400, 560), (1400, 760), color=PLUGIN_INK, dashed=True)
    label(draw, (1410, 660), "扫描目录加载插件 JAR", color=PLUGIN_INK, size=16, anchor="lm")

    box(
        draw,
        (60, 900, 1640, 980),
        "本地 CSV 样例数据（UTF-8，打包进 JAR）",
        "announcements.csv · 各插件 com/opencampus/plugin/<name>/data.csv",
        fill=DATA_FILL,
        title_size=22,
        sub_size=16,
    )
    arrow(draw, (850, 862), (850, 900), color=PLUGIN_INK, dashed=True)

    image.save(ASSETS / "architecture.png")


def build_flow():
    width, height = 1640, 1310
    image = Image.new("RGB", (width, height), "white")
    draw = ImageDraw.Draw(image)

    cx = 620
    left, right = 290, 950
    error_left, error_right = 1080, 1460
    error_center = (error_left + error_right) / 2
    bus_x = 1540

    box(draw, (left, 30, right, 108), "用户输入服务 ID 与查询条件")
    box(draw, (left, 148, right, 226), "Main：解析参数、加载 plugins.properties", fill=CORE_FILL)
    box(
        draw,
        (left, 266, right, 358),
        "ServiceDispatcher：在注册中心查找服务",
        "registry.find(serviceId)",
        fill=CORE_FILL,
    )

    arrow(draw, (cx, 108), (cx, 148))
    arrow(draw, (cx, 226), (cx, 266))
    arrow(draw, (cx, 358), (cx, 375))

    diamond(draw, (cx, 430), 340, 110, "找到服务？")
    diamond(draw, (cx, 560), 340, 110, "配置已启用？")
    arrow(draw, (cx, 485), (cx, 505))
    label(draw, (638, 495), "是", anchor="lm")
    arrow(draw, (cx, 615), (cx, 655))
    label(draw, (638, 635), "是", anchor="lm")

    box(draw, (left, 655, right, 747), "调用 CampusService.query(request)", "内置公告服务或插件实现", fill=SERVICE_FILL)
    diamond(draw, (cx, 820), 380, 120, "抛异常或返回值\n不符合契约？")
    arrow(draw, (cx, 747), (cx, 760))

    box(draw, (left, 915, right, 993), "ResultPrinter 输出统一结果到 CLI")
    arrow(draw, (cx, 880), (cx, 915))
    label(draw, (638, 898), "否", anchor="lm")

    box(draw, (left, 1033, right, 1111), "正常结束（进程退出码 0）", fill=API_FILL)
    arrow(draw, (cx, 993), (cx, 1033))

    errors = [
        ("SERVICE_NOT_FOUND", "注册中心没有该 ID", 388, 472),
        ("SERVICE_DISABLED", "配置中未启用该服务", 518, 602),
        ("PLUGIN_EXECUTION_FAILED", "插件抛异常或结果违约", 778, 862),
    ]
    for text, note, top, bottom in errors:
        box(
            draw,
            (error_left, top, error_right, bottom),
            text,
            note,
            fill=ERROR_FILL,
            outline=ERROR_INK,
            ink=ERROR_INK,
            title_size=21,
            sub_size=15,
        )

    arrow(draw, (800, 430), (error_left, 430), color=ERROR_INK)
    label(draw, (940, 408), "否", color=ERROR_INK, anchor="mm")
    arrow(draw, (800, 560), (error_left, 560), color=ERROR_INK)
    label(draw, (940, 538), "否", color=ERROR_INK, anchor="mm")
    arrow(draw, (810, 820), (error_left, 820), color=ERROR_INK)
    label(draw, (940, 798), "是", color=ERROR_INK, anchor="mm")

    box(
        draw,
        (error_left, 1120, error_right, 1200),
        "输出错误码与原因",
        "不抛异常、不暴露堆栈",
        fill=ERROR_FILL,
        outline=ERROR_INK,
        ink=ERROR_INK,
        title_size=21,
        sub_size=15,
    )

    for _, _, top, bottom in errors:
        draw.line([(error_right, (top + bottom) / 2), (bus_x, (top + bottom) / 2)], fill=ERROR_INK, width=3)
    draw.line([(bus_x, 430), (bus_x, 1160)], fill=ERROR_INK, width=3)
    arrow(draw, (bus_x, 1160), (error_right, 1160), color=ERROR_INK)

    image.save(ASSETS / "flow.png")


def set_style(document, name, size, bold=False, color=None, space_before=0, space_after=6):
    style = document.styles[name]
    style.font.name = "Microsoft YaHei"
    style.font.size = Pt(size)
    style.font.bold = bold
    if color:
        style.font.color.rgb = RGBColor.from_string(color)
    style.element.rPr.rFonts.set(qn("w:eastAsia"), "Microsoft YaHei")
    style.paragraph_format.space_before = Pt(space_before)
    style.paragraph_format.space_after = Pt(space_after)


def add_table(document, header, rows, widths=None):
    table = document.add_table(rows=1, cols=len(header))
    table.style = "Light Grid Accent 1"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    for index, text in enumerate(header):
        cell = table.rows[0].cells[index]
        cell.text = text
        for run in cell.paragraphs[0].runs:
            run.font.bold = True
            run.font.size = Pt(10)
    for row in rows:
        cells = table.add_row().cells
        for index, text in enumerate(row):
            cells[index].text = text
            for run in cells[index].paragraphs[0].runs:
                run.font.size = Pt(10)
    if widths:
        for row in table.rows:
            for index, width in enumerate(widths):
                row.cells[index].width = Inches(width)

    # 行不跨页断开；表头在续页重复，避免出现只剩半个单元格的排版。
    for index, row in enumerate(table.rows):
        tr_pr = row._tr.get_or_add_trPr()
        tr_pr.append(OxmlElement("w:cantSplit"))
        if index == 0:
            tr_pr.append(OxmlElement("w:tblHeader"))

    document.add_paragraph()


def caption(document, text):
    paragraph = document.add_paragraph(text)
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for run in paragraph.runs:
        run.font.size = Pt(9)
        run.font.color.rgb = RGBColor(0x52, 0x60, 0x6D)


def build_document():
    document = Document()
    document.core_properties.title = "OpenCampus Hub 设计文档"
    document.core_properties.subject = "校园服务插件平台：架构、模块、扩展机制与测试方案"
    document.core_properties.author = "OpenCampus Hub 小组"
    document.core_properties.comments = "与 main 分支代码一致，2026-12-07"
    set_style(document, "Normal", 10.5, space_after=6)
    set_style(document, "Title", 26, bold=True, color="1F2933", space_after=4)
    set_style(document, "Heading 1", 16, bold=True, color="1F6FEB", space_before=14, space_after=6)
    set_style(document, "Heading 2", 12.5, bold=True, color="1F2933", space_before=10, space_after=4)

    document.add_paragraph("OpenCampus Hub 设计文档", style="Title")
    subtitle = document.add_paragraph("校园服务插件平台 · v0.1.0 · 2026-12-07")
    for run in subtitle.runs:
        run.font.size = Pt(10)
        run.font.color.rgb = RGBColor(0x52, 0x60, 0x6D)

    document.add_paragraph("仓库：https://github.com/Shunsong17/opencampushub")
    document.add_paragraph(
        "本文档描述系统当前实现，内容与 main 分支代码一致；所有测试数字取自 2026-12-07 的本地实测。"
    )

    document.add_heading("1. 项目概述与需求", level=1)
    document.add_paragraph(
        "OpenCampus Hub 是面向在校学生与教职工的校园服务查询平台。用户通过统一命令行入口查看可用服务，"
        "输入查询条件，由核心调用对应的内置服务或插件，返回结构统一、可核对的结果或可读错误。"
    )
    document.add_heading("1.1 目标用户与场景", level=2)
    document.add_paragraph(
        "典型场景：学生查询公告、课程、图书、食堂与活动信息。全部数据来自仓库内附带的 CSV 样例，"
        "不连接真实教务或校园系统，因此可以在任意机器上离线复现。"
    )
    document.add_heading("1.2 输入与输出", level=2)
    document.add_paragraph(
        "输入：服务 ID 与若干“参数=值”，或交互式菜单中的逐项输入。"
        "输出：统一的结果结构（条目列表 + 字段）或统一错误码（如 SERVICE_NOT_FOUND、SERVICE_DISABLED），"
        "不向用户暴露 Java 异常堆栈。"
    )
    document.add_heading("1.3 范围与完成条件", level=2)
    document.add_paragraph(
        "范围内：公告基础查询、服务注册/发现/调度、四个可独立构建的查询插件（课程、图书、食堂、活动）、"
        "配置启禁用、命令行界面、样例数据、自动化测试、Checkstyle 与 CI 配置。"
    )
    document.add_paragraph(
        "范围外：登录认证与权限、真实数据库或外部 API、Web/移动端、插件市场、热加载、在线安装。"
    )
    document.add_paragraph(
        "完成条件：mvn clean verify 在 JDK 17+ 下通过；四个插件均可独立构建并经 SPI 接入；"
        "禁用与插件失败行为符合契约；README 与本文档内容与代码一致。"
    )

    document.add_heading("2. 总体架构", level=1)
    document.add_paragraph(
        "系统采用分层 + 插件架构：campus-api 定义公共契约，campus-core 负责装配、注册、调度与展示，"
        "业务能力以插件 JAR 的形式在运行时加载。依赖方向固定为单向，插件不得引用核心内部类。"
    )
    document.add_picture(str(ASSETS / "architecture.png"), width=Inches(6.3))
    caption(document, "图 1  总体架构：CLI → 核心 → 公共契约 ← 内置服务与插件 → 本地 CSV 数据")

    document.add_heading("3. 模块设计", level=1)
    add_table(
        document,
        ["模块", "职责", "依赖"],
        [
            ["campus-api", "公共契约：CampusService 接口、元信息、请求、结果、错误码", "无"],
            ["campus-core", "注册中心、调度器、插件加载、配置、CLI、展示、内置公告服务", "campus-api"],
            ["course-plugin", "课程查询插件（名称/星期/时间）", "campus-api"],
            ["library-plugin", "图书查询插件（书名/作者/分类）", "campus-api"],
            ["canteen-plugin", "食堂查询插件（窗口/日期/餐次）", "campus-api"],
            ["activity-plugin", "活动查询插件（关键词/分类/日期）", "campus-api"],
            ["integration-tests", "跨模块集成测试：真实 JAR + 真实核心 + CLI", "campus-api（测试）"],
            ["scripts", "准备插件、启动、构建发行包与解压复验", "—"],
        ],
        widths=[1.4, 3.5, 1.4],
    )

    document.add_heading("3.1 核心内部结构", level=2)
    document.add_paragraph(
        "Main 负责解析命令行参数、加载配置并装配组件；ServiceRegistry 维护 serviceId 到实现的映射，"
        "注册时校验元信息完整性与 API 主版本，拒绝重复 ID；ServiceDispatcher 负责查找、启用判断、"
        "调用与错误映射；PluginLoader 负责目录扫描、类加载与 SPI 发现；CommandLineApp 与 ResultPrinter "
        "负责交互和展示。"
    )
    document.add_heading("3.2 数据流", level=2)
    document.add_paragraph(
        "查询请求由 CLI 组装为 QueryRequest，经调度器路由到具体服务；服务返回 QueryResult，"
        "调度器校验结果契约后交给 ResultPrinter 渲染。整个过程中，插件只看到 campus-api 中的类型。"
    )

    document.add_heading("4. 扩展机制与接口设计", level=1)
    document.add_heading("4.1 服务契约", level=2)
    document.add_paragraph(
        "CampusService 只有两个方法：getMetadata() 返回 ServiceMetadata（服务 ID、名称、说明、参数列表、"
        "API 版本），query(QueryRequest) 返回 QueryResult。QueryResult 由 success、serviceId、message、"
        "items 与 error 组成；无匹配时 success 为 true、items 为空列表，而不是错误。"
    )
    document.add_heading("4.2 错误码", level=2)
    add_table(
        document,
        ["错误码", "产生方", "场景"],
        [
            ["SERVICE_NOT_FOUND", "核心", "注册中心没有该服务 ID"],
            ["SERVICE_DISABLED", "核心", "配置中未启用该服务"],
            ["INVALID_PARAMETER", "核心/服务", "请求非法、缺少有效条件、参数值非法"],
            ["DATA_LOAD_FAILED", "服务", "数据文件缺失或格式错误"],
            ["PLUGIN_LOAD_FAILED", "核心", "插件 JAR 无法加载，记录诊断，不影响其他插件"],
            ["PLUGIN_EXECUTION_FAILED", "核心", "插件抛异常或返回值不符合契约"],
            ["INTERNAL_ERROR", "核心", "元信息读取失败或注册状态不一致"],
            ["NO_MATCH", "保留", "当前不使用；无匹配一律返回成功 + 空列表"],
        ],
        widths=[1.9, 1.1, 3.4],
    )
    document.add_heading("4.3 插件发现与隔离", level=2)
    document.add_paragraph(
        "核心扫描 plugins.directory 下的 JAR，为每个 JAR 建立独立 URLClassLoader，"
        "通过 ServiceLoader.load(CampusService.class, classLoader) 读取 "
        "META-INF/services/com.opencampus.api.CampusService。单个 JAR 损坏或实现类缺失只产生一条诊断，"
        "其余插件照常加载；应用关闭时统一关闭类加载器。"
    )
    document.add_heading("4.4 启用与禁用", level=2)
    document.add_paragraph(
        "配置项形如 <serviceId>.enabled=true。只认 true 为启用，未配置或非法值视为禁用并在启动诊断中提示。"
        "是否启用由核心通过 Predicate<String> 注入调度器，插件自身不读取配置。修改后需重启，不做热加载。"
    )
    document.add_heading("4.5 兼容策略", level=2)
    document.add_paragraph(
        "apiVersion 采用“主.次”格式，核心只接受主版本 1，不兼容插件在注册时被拒绝并给出清晰原因；"
        "新增输出字段视为兼容，删除字段或改变语义需提升主版本。"
    )

    document.add_heading("5. 关键业务流程", level=1)
    document.add_paragraph(
        "图 2 为一次查询的完整流程，包含三个失败分支：服务不存在、服务被禁用、插件异常或返回违约结果。"
        "三类失败都转换为统一错误结果，而不是抛出异常或中断进程。"
    )
    document.add_picture(str(ASSETS / "flow.png"), width=Inches(5.6))
    caption(document, "图 2  查询流程与三条失败分支（错误码由调度器统一映射）")

    document.add_heading("6. 数据与配置", level=1)
    document.add_heading("6.1 样例数据", level=2)
    add_table(
        document,
        ["数据文件", "位置", "结构"],
        [
            ["announcements.csv", "campus-core/src/main/resources", "id,title,category,date,content"],
            ["data.csv（课程）", "course-plugin/src/main/resources", "id,name,teacher,day,time,location"],
            ["data.csv（图书）", "library-plugin 包内", "按图书字段定义"],
            ["data.csv（食堂）", "canteen-plugin 包内", "按食堂字段定义"],
            ["data.csv（活动）", "activity-plugin 包内", "按活动字段定义"],
        ],
        widths=[1.5, 2.3, 2.6],
    )
    document.add_paragraph(
        "数据全部为 UTF-8 编码，随 JAR 打包，不依赖当前工作目录。任意坏行会导致整份数据加载失败并提示行号，"
        "不返回部分数据。项目不使用数据库，也不包含任何敏感信息。"
    )
    document.add_heading("6.2 配置", level=2)
    document.add_paragraph(
        "plugins.properties 支持 plugins.directory 与各服务的 .enabled 开关；相对路径以配置文件所在目录为基准，"
        "因此发行包可以放到任意目录启动。"
    )

    document.add_heading("7. 测试与质量方案", level=1)
    add_table(
        document,
        ["测试类", "数量", "覆盖"],
        [
            ["AnnouncementServiceTest", "35", "关键词、分类、交集、空条件、坏数据、读取失败"],
            ["AnnouncementIntegrationTest", "3", "公告经注册中心与调度器的完整链路"],
            ["MainBuiltinServiceTest", "5", "内置公告在 CLI 目录与查询中可用、禁用行为"],
            ["CommandLineAppTest", "9", "菜单、非法选项、EOF、参数输入、错误展示"],
            ["PluginConfigTest", "7", "启禁用、路径解析、非法布尔值、BOM 防御"],
            ["ServiceRegistryTest", "13", "注册、重复 ID、元信息校验、版本兼容"],
            ["ServiceDispatcherTest", "15", "未找到、禁用、元信息不一致、异常、结果契约"],
            ["PluginLoaderTest", "6", "真实 JAR 发现、坏插件隔离、损坏 JAR、重复关闭"],
            ["ResultPrinterTest", "6", "字段标签、未知字段、错误码、null 容错"],
            ["四个插件 + JAR 集成 + 跨模块", "68", "各插件查询规则、SPI 发现、禁用与隔离行为"],
        ],
        widths=[2.2, 0.8, 3.3],
    )
    document.add_paragraph(
        "当前实测：8 个模块、167 项测试全部通过，Checkstyle 0 违规（Maven 3.9.11 + JDK 21.0.12.1，"
        "编译目标 release 17）。集成测试从测试类路径中排除业务插件，只加载真实构建出的 JAR，"
        "避免“类路径假成功”。"
    )
    document.add_paragraph(
        "故障注入已验证：临时反转课程查询的星期过滤条件后，相关断言按预期失败；恢复后全部通过。"
        "Checkstyle 绑定在 validate 阶段，随 mvn clean verify 一起执行。"
    )

    document.add_heading("8. 设计取舍、局限与后续计划", level=1)
    document.add_heading("8.1 关键取舍", level=2)
    document.add_paragraph(
        "其一，公告服务放在核心而不是做成插件。公告是基础能力，若做成插件则演示时必须先准备 JAR，"
        "反而增加最小可运行路径的长度；代价是核心多了一个业务类，需要靠“插件只依赖 API”的约束保持边界。"
    )
    document.add_paragraph(
        "其二，数据用本地 CSV 而不是数据库。样例数据规模小，CSV 免去部署成本，也让“数据错误”成为可以"
        "稳定演示的失败分支；代价是没有并发写入与查询优化能力。"
    )
    document.add_paragraph(
        "其三，统一结果与错误码而不是抛异常。错误码让 CLI 不需要识别插件类型，也让“禁用”“无匹配”"
        "这类业务状态可以和系统故障区分开；代价是每个服务都要遵守结果契约，核心必须做契约校验。"
    )
    document.add_heading("8.2 局限", level=2)
    document.add_paragraph(
        "未实现热加载与在线安装；无权限与审计；结果字段没有标签元数据，CLI 通过固定映射渲染中文标签，"
        "未知插件的字段只能原样输出；仅在 Windows + JDK 21 下验证，JDK 17 运行环境与 CI 的真实运行记录仍待补充。"
    )
    document.add_heading("8.3 后续计划", level=2)
    document.add_paragraph(
        "补充 CI 实际运行记录与版本 Tag；为结果字段引入标签元数据；增加插件版本的运行时兼容矩阵；"
        "在数据量增大后考虑迁移到嵌入式数据库，并保持现有契约不变。"
    )

    output = ROOT / "docs" / "DESIGN.docx"
    document.save(output)
    return output


if __name__ == "__main__":
    build_architecture()
    build_flow()
    saved = build_document()
    print(f"generated: {saved}")
