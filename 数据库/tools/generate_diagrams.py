from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[1]
OUTPUT_DIR = ROOT / "images"
FONT = ImageFont.load_default()


def write_svg(name: str, content: str) -> None:
    (OUTPUT_DIR / name).write_text(content, encoding="utf-8")


def draw_box(draw: ImageDraw.ImageDraw, xy: tuple[int, int, int, int], title: str, lines: list[str]) -> None:
    draw.rounded_rectangle(xy, radius=12, outline="black", width=2, fill="white")
    x1, y1, x2, _ = xy
    draw.rectangle((x1, y1, x2, y1 + 28), outline="black", fill="#dbeafe")
    draw.text((x1 + 8, y1 + 7), title, fill="black", font=FONT)
    current_y = y1 + 36
    for line in lines:
        draw.text((x1 + 8, current_y), line, fill="black", font=FONT)
        current_y += 14


def draw_arrow(draw: ImageDraw.ImageDraw, start: tuple[int, int], end: tuple[int, int], label: str) -> None:
    draw.line((start, end), fill="black", width=2)
    draw.polygon(
        [(end[0], end[1]), (end[0] - 8, end[1] - 4), (end[0] - 8, end[1] + 4)],
        fill="black",
    )
    mid_x = (start[0] + end[0]) // 2
    mid_y = (start[1] + end[1]) // 2 - 12
    draw.text((mid_x, mid_y), label, fill="black", font=FONT)


def generate_er_svg() -> str:
    return """<svg xmlns="http://www.w3.org/2000/svg" width="1280" height="860" viewBox="0 0 1280 860">
<rect width="1280" height="860" fill="white"/>
<style>
text { font-family: Arial, sans-serif; font-size: 16px; fill: #111827; }
.title { font-size: 20px; font-weight: bold; }
.box { fill: #ffffff; stroke: #111827; stroke-width: 2; rx: 12; ry: 12; }
.head { fill: #dbeafe; stroke: #111827; stroke-width: 2; }
.line { stroke: #111827; stroke-width: 2; fill: none; }
</style>
<text x="40" y="40" class="title">电影行业数据库 ER 图</text>

<rect x="40" y="80" width="230" height="120" class="box"/>
<rect x="40" y="80" width="230" height="30" class="head"/>
<text x="52" y="100">production_companies</text>
<text x="52" y="128">PK company_id</text>
<text x="52" y="150">UK company_code</text>
<text x="52" y="172">name, city</text>

<rect x="340" y="80" width="250" height="150" class="box"/>
<rect x="340" y="80" width="250" height="30" class="head"/>
<text x="352" y="100">movies</text>
<text x="352" y="128">PK movie_id</text>
<text x="352" y="150">UK movie_code</text>
<text x="352" y="172">title, release_year</text>
<text x="352" y="194">duration_minutes, synopsis</text>
<text x="352" y="216">FK production_company_id</text>

<rect x="700" y="60" width="200" height="100" class="box"/>
<rect x="700" y="60" width="200" height="30" class="head"/>
<text x="712" y="80">genres</text>
<text x="712" y="108">PK genre_id</text>
<text x="712" y="130">UK genre_name</text>

<rect x="700" y="200" width="220" height="100" class="box"/>
<rect x="700" y="200" width="220" height="30" class="head"/>
<text x="712" y="220">movie_genres</text>
<text x="712" y="248">PK/FK movie_id</text>
<text x="712" y="270">PK/FK genre_id</text>

<rect x="980" y="60" width="220" height="100" class="box"/>
<rect x="980" y="60" width="220" height="30" class="head"/>
<text x="992" y="80">directors</text>
<text x="992" y="108">PK director_id</text>
<text x="992" y="130">full_name, birth_date</text>

<rect x="980" y="200" width="220" height="100" class="box"/>
<rect x="980" y="200" width="220" height="30" class="head"/>
<text x="992" y="220">movie_directors</text>
<text x="992" y="248">PK/FK movie_id</text>
<text x="992" y="270">PK/FK director_id</text>

<rect x="260" y="350" width="230" height="110" class="box"/>
<rect x="260" y="350" width="230" height="30" class="head"/>
<text x="272" y="370">actors</text>
<text x="272" y="398">PK actor_id</text>
<text x="272" y="420">full_name, birth_date</text>

<rect x="520" y="350" width="240" height="130" class="box"/>
<rect x="520" y="350" width="240" height="30" class="head"/>
<text x="532" y="370">roles</text>
<text x="532" y="398">PK role_id</text>
<text x="532" y="420">FK movie_id, FK actor_id</text>
<text x="532" y="442">role_name, billing_order</text>

<rect x="820" y="350" width="260" height="130" class="box"/>
<rect x="820" y="350" width="260" height="30" class="head"/>
<text x="832" y="370">narrations</text>
<text x="832" y="398">PK narration_id</text>
<text x="832" y="420">FK movie_id, FK actor_id</text>
<text x="832" y="442">sequence_no, content</text>

<line x1="270" y1="140" x2="340" y2="140" class="line"/>
<text x="286" y="132">1:N</text>

<line x1="590" y1="140" x2="700" y2="250" class="line"/>
<text x="625" y="174">M:N</text>
<line x1="810" y1="160" x2="810" y2="200" class="line"/>
<line x1="900" y1="110" x2="980" y2="110" class="line"/>
<line x1="590" y1="140" x2="980" y2="250" class="line"/>
<text x="865" y="182">M:N</text>

<line x1="460" y1="230" x2="460" y2="350" class="line"/>
<line x1="460" y1="350" x2="520" y2="350" class="line"/>
<text x="470" y="300">1:N</text>

<line x1="490" y1="405" x2="520" y2="405" class="line"/>
<text x="496" y="395">1:N</text>

<line x1="590" y1="230" x2="860" y2="350" class="line"/>
<text x="700" y="300">1:N</text>

<line x1="490" y1="405" x2="820" y2="405" class="line"/>
<text x="650" y="395">1:N</text>
</svg>
"""


def generate_architecture_svg() -> str:
    return """<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="720" viewBox="0 0 1200 720">
<rect width="1200" height="720" fill="white"/>
<style>
text { font-family: Arial, sans-serif; font-size: 17px; fill: #111827; }
.title { font-size: 20px; font-weight: bold; }
.box { fill: #ffffff; stroke: #111827; stroke-width: 2; rx: 12; ry: 12; }
.head { fill: #d1fae5; stroke: #111827; stroke-width: 2; }
.line { stroke: #111827; stroke-width: 2; fill: none; }
</style>
<text x="40" y="40" class="title">电影行业数据库系统架构示意图</text>

<rect x="70" y="120" width="220" height="110" class="box"/>
<rect x="70" y="120" width="220" height="30" class="head"/>
<text x="85" y="140">用户 / 答辩演示者</text>
<text x="85" y="170">执行 Python CLI</text>
<text x="85" y="194">查看报告与图文件</text>

<rect x="370" y="110" width="260" height="150" class="box"/>
<rect x="370" y="110" width="260" height="30" class="head"/>
<text x="384" y="130">演示程序层</text>
<text x="384" y="160">run.py</text>
<text x="384" y="184">app/cli.py</text>
<text x="384" y="208">app/services.py</text>
<text x="384" y="232">app/db.py + config.py</text>

<rect x="720" y="110" width="260" height="150" class="box"/>
<rect x="720" y="110" width="260" height="30" class="head"/>
<text x="734" y="130">数据库层</text>
<text x="734" y="160">MySQL 8.0</text>
<text x="734" y="184">01_schema.sql</text>
<text x="734" y="208">02_seed.sql</text>
<text x="734" y="232">03_queries.sql</text>

<rect x="370" y="360" width="260" height="170" class="box"/>
<rect x="370" y="360" width="260" height="30" class="head"/>
<text x="384" y="380">文档与图形层</text>
<text x="384" y="410">数据库设计文档</text>
<text x="384" y="434">分析报告</text>
<text x="384" y="458">使用说明书</text>
<text x="384" y="482">ER图 / 架构图 / 模块图</text>

<rect x="720" y="370" width="260" height="160" class="box"/>
<rect x="720" y="370" width="260" height="30" class="head"/>
<text x="734" y="390">辅助脚本层</text>
<text x="734" y="420">tools/generate_diagrams.py</text>
<text x="734" y="444">requirements.txt</text>
<text x="734" y="468">环境变量配置</text>

<line x1="290" y1="175" x2="370" y2="175" class="line"/>
<polygon points="370,175 360,170 360,180" fill="#111827"/>
<text x="305" y="165">操作</text>

<line x1="630" y1="175" x2="720" y2="175" class="line"/>
<polygon points="720,175 710,170 710,180" fill="#111827"/>
<text x="650" y="165">读写</text>

<line x1="500" y1="260" x2="500" y2="360" class="line"/>
<polygon points="500,360 495,350 505,350" fill="#111827"/>
<text x="512" y="320">输出说明材料</text>

<line x1="850" y1="260" x2="850" y2="370" class="line"/>
<polygon points="850,370 845,360 855,360" fill="#111827"/>
<text x="862" y="320">生成资源</text>

<line x1="630" y1="445" x2="720" y2="445" class="line"/>
<polygon points="720,445 710,440 710,450" fill="#111827"/>
<text x="650" y="435">引用</text>
</svg>
"""


def generate_module_svg() -> str:
    return """<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="760" viewBox="0 0 1200 760">
<rect width="1200" height="760" fill="white"/>
<style>
text { font-family: Arial, sans-serif; font-size: 16px; fill: #111827; }
.title { font-size: 20px; font-weight: bold; }
.box { fill: #ffffff; stroke: #111827; stroke-width: 2; rx: 12; ry: 12; }
.head { fill: #fde68a; stroke: #111827; stroke-width: 2; }
.line { stroke: #111827; stroke-width: 2; fill: none; }
</style>
<text x="40" y="40" class="title">系统功能模块图</text>

<rect x="440" y="70" width="300" height="90" class="box"/>
<rect x="440" y="70" width="300" height="30" class="head"/>
<text x="455" y="90">电影行业数据库系统</text>
<text x="455" y="120">数据库 + CLI 演示程序</text>

<rect x="80" y="250" width="220" height="160" class="box"/>
<rect x="80" y="250" width="220" height="30" class="head"/>
<text x="94" y="270">数据基础模块</text>
<text x="94" y="302">演员管理</text>
<text x="94" y="326">导演管理</text>
<text x="94" y="350">出品公司管理</text>
<text x="94" y="374">类别管理</text>

<rect x="350" y="250" width="220" height="160" class="box"/>
<rect x="350" y="250" width="220" height="30" class="head"/>
<text x="364" y="270">电影业务模块</text>
<text x="364" y="302">电影新增</text>
<text x="364" y="326">电影修改</text>
<text x="364" y="350">电影删除</text>
<text x="364" y="374">电影查询</text>

<rect x="620" y="250" width="220" height="160" class="box"/>
<rect x="620" y="250" width="220" height="30" class="head"/>
<text x="634" y="270">关系维护模块</text>
<text x="634" y="302">绑定类别</text>
<text x="634" y="326">绑定导演</text>
<text x="634" y="350">维护角色</text>
<text x="634" y="374">维护旁白</text>

<rect x="890" y="250" width="220" height="160" class="box"/>
<rect x="890" y="250" width="220" height="30" class="head"/>
<text x="904" y="270">综合查询模块</text>
<text x="904" y="302">电影详情</text>
<text x="904" y="326">演员参演情况</text>
<text x="904" y="350">导演影片列表</text>
<text x="904" y="374">公司与类别查询</text>

<rect x="440" y="520" width="300" height="140" class="box"/>
<rect x="440" y="520" width="300" height="30" class="head"/>
<text x="454" y="540">交付物输出模块</text>
<text x="454" y="572">分析报告与设计文档</text>
<text x="454" y="596">使用说明书</text>
<text x="454" y="620">ER图 / 架构图 / 模块图</text>

<line x1="590" y1="160" x2="190" y2="250" class="line"/>
<line x1="590" y1="160" x2="460" y2="250" class="line"/>
<line x1="590" y1="160" x2="730" y2="250" class="line"/>
<line x1="590" y1="160" x2="1000" y2="250" class="line"/>
<line x1="190" y1="410" x2="590" y2="520" class="line"/>
<line x1="460" y1="410" x2="590" y2="520" class="line"/>
<line x1="730" y1="410" x2="590" y2="520" class="line"/>
<line x1="1000" y1="410" x2="590" y2="520" class="line"/>
</svg>
"""


def generate_er_png() -> None:
    image = Image.new("RGB", (1280, 860), "white")
    draw = ImageDraw.Draw(image)
    draw.text((40, 20), "电影行业数据库 ER 图", fill="black", font=FONT)

    draw_box(draw, (40, 80, 270, 200), "production_companies", ["PK company_id", "UK company_code", "name", "city"])
    draw_box(draw, (340, 80, 590, 230), "movies", ["PK movie_id", "UK movie_code", "title", "release_year", "duration_minutes", "FK company_id"])
    draw_box(draw, (700, 60, 900, 160), "genres", ["PK genre_id", "UK genre_name"])
    draw_box(draw, (700, 200, 920, 300), "movie_genres", ["PK/FK movie_id", "PK/FK genre_id"])
    draw_box(draw, (980, 60, 1200, 160), "directors", ["PK director_id", "full_name", "birth_date"])
    draw_box(draw, (980, 200, 1200, 300), "movie_directors", ["PK/FK movie_id", "PK/FK director_id"])
    draw_box(draw, (260, 350, 490, 460), "actors", ["PK actor_id", "full_name", "birth_date"])
    draw_box(draw, (520, 350, 760, 480), "roles", ["PK role_id", "FK movie_id", "FK actor_id", "role_name", "billing_order"])
    draw_box(draw, (820, 350, 1080, 480), "narrations", ["PK narration_id", "FK movie_id", "FK actor_id", "sequence_no", "content"])

    draw_arrow(draw, (270, 140), (340, 140), "1:N")
    draw_arrow(draw, (590, 140), (700, 240), "M:N")
    draw_arrow(draw, (900, 110), (980, 110), "1:N")
    draw_arrow(draw, (590, 140), (980, 240), "M:N")
    draw_arrow(draw, (460, 230), (540, 350), "1:N")
    draw_arrow(draw, (490, 405), (520, 405), "1:N")
    draw_arrow(draw, (590, 230), (840, 350), "1:N")
    draw_arrow(draw, (490, 420), (820, 420), "1:N")

    image.save(OUTPUT_DIR / "er_diagram.png")


def generate_architecture_png() -> None:
    image = Image.new("RGB", (1200, 720), "white")
    draw = ImageDraw.Draw(image)
    draw.text((40, 20), "电影行业数据库系统架构示意图", fill="black", font=FONT)

    draw_box(draw, (70, 120, 290, 230), "用户 / 演示者", ["执行 CLI", "查看文档", "查看图片"])
    draw_box(draw, (370, 110, 630, 260), "演示程序层", ["run.py", "app/cli.py", "app/services.py", "app/db.py", "app/config.py"])
    draw_box(draw, (720, 110, 980, 260), "数据库层", ["MySQL 8.0", "01_schema.sql", "02_seed.sql", "03_queries.sql"])
    draw_box(draw, (370, 360, 630, 530), "文档与图形层", ["设计文档", "分析报告", "使用说明书", "ER图 / 架构图 / 模块图"])
    draw_box(draw, (720, 370, 980, 530), "辅助脚本层", ["generate_diagrams.py", "requirements.txt", "环境变量配置"])

    draw_arrow(draw, (290, 175), (370, 175), "操作")
    draw_arrow(draw, (630, 175), (720, 175), "读写")
    draw_arrow(draw, (500, 260), (500, 360), "输出")
    draw_arrow(draw, (850, 260), (850, 370), "生成")
    draw_arrow(draw, (630, 445), (720, 445), "引用")

    image.save(OUTPUT_DIR / "system_architecture.png")


def generate_module_png() -> None:
    image = Image.new("RGB", (1200, 760), "white")
    draw = ImageDraw.Draw(image)
    draw.text((40, 20), "系统功能模块图", fill="black", font=FONT)

    draw_box(draw, (440, 70, 740, 160), "电影行业数据库系统", ["数据库 + CLI 演示程序"])
    draw_box(draw, (80, 250, 300, 410), "数据基础模块", ["演员管理", "导演管理", "出品公司管理", "类别管理"])
    draw_box(draw, (350, 250, 570, 410), "电影业务模块", ["电影新增", "电影修改", "电影删除", "电影查询"])
    draw_box(draw, (620, 250, 840, 410), "关系维护模块", ["绑定类别", "绑定导演", "维护角色", "维护旁白"])
    draw_box(draw, (890, 250, 1110, 410), "综合查询模块", ["电影详情", "演员参演", "导演影片", "公司/类别查询"])
    draw_box(draw, (440, 520, 740, 660), "交付物输出模块", ["分析报告", "设计文档", "使用说明书", "ER图/架构图/模块图"])

    draw_arrow(draw, (590, 160), (190, 250), "")
    draw_arrow(draw, (590, 160), (460, 250), "")
    draw_arrow(draw, (590, 160), (730, 250), "")
    draw_arrow(draw, (590, 160), (1000, 250), "")
    draw_arrow(draw, (190, 410), (590, 520), "")
    draw_arrow(draw, (460, 410), (590, 520), "")
    draw_arrow(draw, (730, 410), (590, 520), "")
    draw_arrow(draw, (1000, 410), (590, 520), "")

    image.save(OUTPUT_DIR / "function_modules.png")


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    write_svg("er_diagram.svg", generate_er_svg())
    write_svg("system_architecture.svg", generate_architecture_svg())
    write_svg("function_modules.svg", generate_module_svg())

    generate_er_png()
    generate_architecture_png()
    generate_module_png()
    print("Diagrams generated in images/")


if __name__ == "__main__":
    main()
