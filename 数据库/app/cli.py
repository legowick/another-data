from __future__ import annotations

from pathlib import Path
from textwrap import shorten

from mysql.connector import Error

from app.config import load_config
from app.services import MovieDatabaseService


def print_banner() -> None:
    print("\n电影行业数据库演示程序")
    print("-" * 32)


def print_menu() -> None:
    print(
        """
1. 初始化数据库
2. 查看仪表盘统计
3. 查看电影列表
4. 新增电影
5. 修改电影
6. 删除电影
7. 查看演员列表
8. 新增演员
9. 查看导演列表
10. 新增导演
11. 查看公司列表
12. 新增公司
13. 新增电影类别
14. 绑定电影类别
15. 绑定电影导演
16. 新增角色
17. 新增旁白
18. 查询电影详情
19. 查询演员参演情况
20. 查询导演执导电影
21. 查询公司出品电影
22. 按类别查询电影
0. 退出
""".strip()
    )


def prompt(message: str) -> str:
    return input(f"{message}: ").strip()


def prompt_int(message: str) -> int:
    while True:
        value = prompt(message)
        try:
            return int(value)
        except ValueError:
            print("请输入整数。")


def print_rows(rows: list[dict]) -> None:
    if not rows:
        print("没有查询到数据。")
        return

    headers = list(rows[0].keys())
    widths = {
        header: max(len(header), *(len(str(row.get(header, ""))) for row in rows))
        for header in headers
    }
    widths = {key: min(value, 28) for key, value in widths.items()}

    header_line = " | ".join(f"{name:{widths[name]}}" for name in headers)
    print(header_line)
    print("-" * len(header_line))
    for row in rows:
        values = [
            f"{shorten(str(row.get(name, '')), width=widths[name], placeholder='...'):{widths[name]}}"
            for name in headers
        ]
        print(" | ".join(values))


def run() -> None:
    config = load_config()
    service = MovieDatabaseService(config=config, project_root=Path(__file__).resolve().parents[1])

    print_banner()
    print(
        f"当前连接配置: host={config.host}, port={config.port}, "
        f"user={config.user}, database={config.database}"
    )

    while True:
        print_menu()
        choice = prompt("请选择功能编号")

        try:
            if choice == "1":
                service.initialize_database()
                print("数据库初始化完成。")
            elif choice == "2":
                print_rows(service.dashboard_counts())
            elif choice == "3":
                print_rows(service.list_movies())
            elif choice == "4":
                result = service.add_movie(
                    movie_code=prompt("电影编号"),
                    title=prompt("电影名称"),
                    release_year=prompt_int("发行年份"),
                    duration_minutes=prompt_int("时长（分钟）"),
                    company_code=prompt("出品公司编号"),
                    synopsis=prompt("情节概要"),
                    poster_url=prompt("海报地址（可留空）"),
                )
                print(f"已新增 {result} 条电影记录。")
            elif choice == "5":
                result = service.update_movie(
                    movie_code=prompt("待修改电影编号"),
                    duration_minutes=prompt_int("新时长（分钟）"),
                    synopsis=prompt("新情节概要"),
                )
                print(f"已修改 {result} 条电影记录。")
            elif choice == "6":
                result = service.delete_movie(prompt("待删除电影编号"))
                print(f"已删除 {result} 条电影记录。")
            elif choice == "7":
                print_rows(service.list_actors_all())
            elif choice == "8":
                result = service.add_actor(
                    full_name=prompt("演员姓名"),
                    birth_date=prompt("出生日期（YYYY-MM-DD）"),
                )
                print(f"已新增 {result} 条演员记录。")
            elif choice == "9":
                print_rows(service.list_directors_all())
            elif choice == "10":
                result = service.add_director(
                    full_name=prompt("导演姓名"),
                    birth_date=prompt("出生日期（YYYY-MM-DD）"),
                )
                print(f"已新增 {result} 条导演记录。")
            elif choice == "11":
                print_rows(service.list_companies_all())
            elif choice == "12":
                result = service.add_company(
                    company_code=prompt("公司编号"),
                    name=prompt("公司名称"),
                    city=prompt("所在城市"),
                )
                print(f"已新增 {result} 条公司记录。")
            elif choice == "13":
                result = service.add_genre(prompt("类别名称"))
                print(f"已新增 {result} 条类别记录。")
            elif choice == "14":
                result = service.attach_genre(
                    movie_code=prompt("电影编号"),
                    genre_name=prompt("类别名称"),
                )
                print(f"已绑定 {result} 条电影类别关系。")
            elif choice == "15":
                result = service.attach_director(
                    movie_code=prompt("电影编号"),
                    director_name=prompt("导演姓名"),
                )
                print(f"已绑定 {result} 条电影导演关系。")
            elif choice == "16":
                result = service.add_role(
                    movie_code=prompt("电影编号"),
                    actor_name=prompt("演员姓名"),
                    role_name=prompt("角色名称"),
                    billing_order=prompt_int("署名顺序"),
                )
                print(f"已新增 {result} 条角色记录。")
            elif choice == "17":
                result = service.add_narration(
                    movie_code=prompt("电影编号"),
                    actor_name=prompt("旁白演员姓名"),
                    sequence_no=prompt_int("旁白序号"),
                    content=prompt("旁白内容"),
                )
                print(f"已新增 {result} 条旁白记录。")
            elif choice == "18":
                print_rows(service.movie_details(prompt("电影编号")))
            elif choice == "19":
                print_rows(service.actor_filmography(prompt("演员姓名")))
            elif choice == "20":
                print_rows(service.director_movies(prompt("导演姓名")))
            elif choice == "21":
                print_rows(service.company_movies(prompt("公司编号")))
            elif choice == "22":
                print_rows(service.genre_movies(prompt("类别名称")))
            elif choice == "0":
                print("程序结束。")
                break
            else:
                print("无效选项，请重新输入。")
        except Error as error:
            print(f"数据库操作失败: {service.format_error(error)}")
        except KeyboardInterrupt:
            print("\n已取消当前输入。")
