from __future__ import annotations

from functools import wraps
from pathlib import Path
from typing import Any, Callable

from flask import Flask, flash, redirect, render_template, request, session, url_for
from mysql.connector import Error

from app.config import load_config
from app.ingestion import ExternalMovieIngestionService
from app.services import MovieDatabaseService
from app.validators import ValidationError, validate_password_plain, validate_score_0_to_5, validate_username


def create_app() -> Flask:
    app = Flask(__name__)
    app.config["SECRET_KEY"] = "movie-industry-demo-secret"

    config = load_config()
    project_root = Path(__file__).resolve().parents[1]
    service = MovieDatabaseService(config=config, project_root=project_root)
    ingestion_service = ExternalMovieIngestionService()
    default_page_size = 20

    def normalize_page(value: str | None) -> int:
        if not value:
            return 1
        return max(int(value), 1) if value.isdigit() else 1

    def counts_with_labels() -> list[dict[str, str | int]]:
        labels = {
            "movies": "电影数量",
            "actors": "演员数量",
            "directors": "导演数量",
            "companies": "出品公司数量",
            "genres": "类别数量",
        }
        return [
            {"item": labels.get(row["item"], row["item"]), "total": row["total"]}
            for row in service.dashboard_counts()
        ]

    def admin_required(view: Callable[..., Any]) -> Callable[..., Any]:
        @wraps(view)
        def wrapped(*args: Any, **kwargs: Any) -> Any:
            if session.get("role") != "admin":
                flash("需要管理员权限。", "error")
                return redirect(url_for("login", next=request.path))
            return view(*args, **kwargs)

        return wrapped

    def user_only(view: Callable[..., Any]) -> Callable[..., Any]:
        @wraps(view)
        def wrapped(*args: Any, **kwargs: Any) -> Any:
            if session.get("role") != "user" or "account_id" not in session:
                flash("请使用普通用户账号登录后进行此操作。", "error")
                return redirect(url_for("login", next=request.path))
            return view(*args, **kwargs)

        return wrapped

    @app.context_processor
    def inject_auth() -> dict[str, Any]:
        role = session.get("role")
        return {
            "is_admin": role == "admin",
            "is_user": role == "user",
            "is_guest": role not in ("admin", "user"),
            "account_username": session.get("username", ""),
        }

    @app.before_request
    def require_authentication() -> Any:
        role = session.get("role")
        endpoint = request.endpoint
        if endpoint is None or endpoint == "static":
            return None
        if endpoint in ("login", "register", "logout"):
            return None
        if endpoint == "index" and role not in ("admin", "user"):
            return None
        if role not in ("admin", "user"):
            flash("请先登录后再访问。", "error")
            return redirect(url_for("login", next=request.path))
        return None

    @app.route("/")
    def index() -> str:
        role = session.get("role")
        if role == "admin":
            snapshot = service.dashboard_snapshot()
            return render_template(
                "dashboard.html",
                counts=counts_with_labels(),
                recent_movies=snapshot["recent_movies"],
                schema_tables=service.database_schema_overview(),
            )
        if role == "user":
            return redirect(url_for("movies"))
        return render_template("portal.html")

    @app.route("/user")
    def user_home() -> str:
        return redirect(url_for("movies"))

    @app.route("/login", methods=["GET", "POST"])
    def login() -> str:
        next_url = (request.args.get("next") or request.form.get("next") or "").strip()
        if request.method == "POST":
            username = request.form.get("username", "").strip()
            password = request.form.get("password", "")
            account = service.authenticate(username, password)
            if not account:
                flash("账号或密码错误。", "error")
                return render_template("login.html", next=next_url)
            session["account_id"] = account["account_id"]
            session["username"] = account["username"]
            session["role"] = account["role"]
            flash("登录成功。", "success")
            if next_url.startswith("/"):
                return redirect(next_url)
            if account["role"] == "admin":
                return redirect(url_for("index"))
            return redirect(url_for("movies"))
        return render_template("login.html", next=next_url)

    @app.route("/register", methods=["GET", "POST"])
    def register() -> str:
        if request.method == "POST":
            try:
                username = validate_username(request.form.get("username", ""))
                password = request.form.get("password", "")
                password_confirm = request.form.get("password_confirm", "")
                validate_password_plain(password)
                if password != password_confirm:
                    raise ValidationError("两次输入的密码不一致。")
            except ValidationError as err:
                flash(str(err), "error")
                return render_template("register.html")
            ok, msg = service.create_user_account(username, password)
            flash(msg, "success" if ok else "error")
            if ok:
                return redirect(url_for("login"))
        return render_template("register.html")

    @app.route("/logout", methods=["GET", "POST"])
    def logout() -> str:
        session.clear()
        flash("已退出登录。", "success")
        return redirect(url_for("index"))

    @app.post("/initialize")
    @admin_required
    def initialize_database() -> str:
        try:
            service.initialize_database()
            flash("数据库已重建并导入演示数据。", "success")
        except Error as error:
            flash(service.format_error(error), "error")
        return redirect(url_for("index"))

    @app.route("/movies")
    def movies() -> str:
        query = request.args.get("q", "").strip()
        return render_template("movies.html", movies=service.list_movies(query), query=query)

    @app.route("/movies/new", methods=["GET", "POST"])
    @admin_required
    def new_movie() -> str:
        if request.method == "POST":
            try:
                result = service.add_movie_with_relations(
                    movie_code=request.form["movie_code"].strip(),
                    title=request.form["title"].strip(),
                    release_year=int(request.form["release_year"]),
                    duration_minutes=int(request.form["duration_minutes"]),
                    company_code=request.form["company_code"].strip(),
                    synopsis=request.form.get("synopsis", "").strip(),
                    poster_url=request.form.get("poster_url", "").strip(),
                    genre_names=request.form.getlist("genres"),
                    director_names=request.form.getlist("directors"),
                )
                if result == 0:
                    flash("新增失败：请选择已存在的出品公司。", "error")
                else:
                    flash("电影已新增。", "success")
                    return redirect(url_for("movies"))
            except Error as error:
                flash(service.format_error(error), "error")

        return render_template(
            "movie_form.html",
            companies=service.list_companies_all(),
            genres=service.list_genres_all(),
            directors=service.list_directors_all(),
        )

    @app.route("/movies/<movie_code>")
    def movie_detail(movie_code: str) -> str:
        detail = service.movie_detail_view(movie_code)
        if not detail:
            flash("未找到该电影。", "error")
            return redirect(url_for("movies"))
        movie_id = int(detail["movie"]["movie_id"])
        stats = service.movie_rating_stats(movie_id)
        review_page = normalize_page(request.args.get("review_page"))
        reviews, rev_total = service.list_movie_reviews_page(
            movie_id, review_page, page_size=default_page_size
        )
        rev_total_pages = (rev_total + default_page_size - 1) // default_page_size
        if rev_total_pages > 0 and review_page > rev_total_pages:
            review_page = rev_total_pages
            reviews, rev_total = service.list_movie_reviews_page(
                movie_id, review_page, page_size=default_page_size
            )
        avg_rating = stats["avg_score"]
        rating_count = stats["rating_count"]
        full_stars = 0
        partial_star_pct = 0
        if avg_rating is not None:
            full_stars = int(avg_rating // 1)
            partial = round(float(avg_rating) - full_stars, 2)
            if full_stars >= 5:
                full_stars = 5
                partial = 0.0
            partial_star_pct = int(round(partial * 100)) if partial > 0 else 0
        user_score: float | None = None
        user_has_review = False
        if session.get("role") == "user":
            aid = int(session["account_id"])
            ur = service.get_user_rating(movie_id, aid)
            if ur:
                user_score = float(ur["score"])
            user_has_review = service.user_has_movie_review(movie_id, aid)
        return render_template(
            "movie_detail.html",
            detail=detail,
            avg_rating=avg_rating,
            rating_count=rating_count,
            full_stars=full_stars,
            partial_star_pct=partial_star_pct,
            reviews=reviews,
            review_page=review_page,
            review_total=rev_total,
            review_total_pages=rev_total_pages,
            user_score=user_score,
            user_has_review=user_has_review,
        )

    @app.post("/movies/<movie_code>/rate")
    @user_only
    def rate_movie(movie_code: str) -> str:
        detail = service.movie_detail_view(movie_code)
        if not detail:
            flash("未找到该电影。", "error")
            return redirect(url_for("movies"))
        movie_id = int(detail["movie"]["movie_id"])
        account_id = int(session["account_id"])
        try:
            score = validate_score_0_to_5(request.form.get("score", ""))
        except ValidationError as err:
            flash(str(err), "error")
            return redirect(f"{url_for('movie_detail', movie_code=movie_code)}#rating-section")
        try:
            service.upsert_movie_rating(movie_id, account_id, score)
            flash("评分已保存。", "success")
        except Error as error:
            flash(service.format_error(error), "error")
        return redirect(f"{url_for('movie_detail', movie_code=movie_code)}#rating-section")

    @app.post("/movies/<movie_code>/review")
    @user_only
    def review_movie(movie_code: str) -> str:
        detail = service.movie_detail_view(movie_code)
        if not detail:
            flash("未找到该电影。", "error")
            return redirect(url_for("movies"))
        movie_id = int(detail["movie"]["movie_id"])
        account_id = int(session["account_id"])
        content = request.form.get("content", "")
        ok, msg = service.insert_movie_review(movie_id, account_id, content)
        flash(msg, "success" if ok else "error")
        return redirect(f"{url_for('movie_detail', movie_code=movie_code)}#reviews-section")

    @app.post("/movies/<movie_code>/delete")
    @admin_required
    def delete_movie(movie_code: str) -> str:
        try:
            deleted = service.delete_movie(movie_code)
            if deleted:
                flash("电影已删除。", "success")
            else:
                flash("未找到需要删除的电影。", "error")
        except Error as error:
            flash(service.format_error(error), "error")
        return redirect(url_for("movies"))

    @app.route("/actors", methods=["GET", "POST"])
    def actors() -> str:
        page = normalize_page(request.args.get("page"))
        actor_name = request.args.get("actor_name", "").strip()
        query_page = normalize_page(request.args.get("query_page"))
        query_results: list[dict[str, str | int]] = []
        query_total = 0
        query_total_pages = 0
        if request.method == "POST":
            if session.get("role") != "admin":
                flash("需要管理员权限。", "error")
                return redirect(url_for("actors", page=page, actor_name=actor_name, query_page=query_page))
            try:
                service.add_actor(
                    full_name=request.form["full_name"].strip(),
                    birth_date=request.form["birth_date"].strip(),
                )
                flash("演员已新增。", "success")
                return redirect(
                    url_for("actors", page=page, actor_name=actor_name, query_page=query_page)
                )
            except Error as error:
                flash(service.format_error(error), "error")
        items, total = service.list_actors(page=page, page_size=default_page_size)
        total_pages = (total + default_page_size - 1) // default_page_size
        if total_pages > 0 and page > total_pages:
            page = total_pages
            items, total = service.list_actors(page=page, page_size=default_page_size)
        if actor_name:
            query_results, query_total = service.actor_participated_movies(
                actor_name,
                page=query_page,
                page_size=default_page_size,
            )
            query_total_pages = (query_total + default_page_size - 1) // default_page_size
            if query_total_pages > 0 and query_page > query_total_pages:
                query_page = query_total_pages
                query_results, query_total = service.actor_participated_movies(
                    actor_name,
                    page=query_page,
                    page_size=default_page_size,
                )
        elif request.args.get("query_page"):
            flash("请输入演员姓名后再查询参演电影。", "error")
        return render_template(
            "actors.html",
            items=items,
            total=total,
            page_size=default_page_size,
            current_page=page,
            total_pages=total_pages,
            actor_name=actor_name,
            query_results=query_results,
            query_total=query_total,
            query_page=query_page,
            query_total_pages=query_total_pages,
        )

    @app.post("/actors/<int:actor_id>/delete")
    @admin_required
    def delete_actor(actor_id: int) -> str:
        try:
            ok, message = service.delete_actor_safe(actor_id)
            flash(message, "success" if ok else "error")
        except Error as error:
            flash(service.format_error(error), "error")
        return redirect(url_for("actors"))

    @app.route("/directors", methods=["GET", "POST"])
    def directors() -> str:
        page = normalize_page(request.args.get("page"))
        selected_director_id = request.args.get("director_id", "").strip()
        movies_page = normalize_page(request.args.get("movies_page"))
        directed_movies: list[dict[str, str | int]] = []
        movies_total = 0
        movies_total_pages = 0
        selected_director_name = ""
        if request.method == "POST":
            if session.get("role") != "admin":
                flash("需要管理员权限。", "error")
                return redirect(
                    url_for(
                        "directors",
                        page=page,
                        director_id=selected_director_id,
                        movies_page=movies_page,
                    )
                )
            try:
                service.add_director(
                    full_name=request.form["full_name"].strip(),
                    birth_date=request.form["birth_date"].strip(),
                )
                flash("导演已新增。", "success")
                return redirect(
                    url_for(
                        "directors",
                        page=page,
                        director_id=selected_director_id,
                        movies_page=movies_page,
                    )
                )
            except Error as error:
                flash(service.format_error(error), "error")
        items, total = service.list_directors(page=page, page_size=default_page_size)
        total_pages = (total + default_page_size - 1) // default_page_size
        if total_pages > 0 and page > total_pages:
            page = total_pages
            items, total = service.list_directors(page=page, page_size=default_page_size)
        if selected_director_id.isdigit():
            directed_movies, movies_total = service.director_movies_by_director_id(
                int(selected_director_id),
                page=movies_page,
                page_size=default_page_size,
            )
            movies_total_pages = (movies_total + default_page_size - 1) // default_page_size
            if movies_total_pages > 0 and movies_page > movies_total_pages:
                movies_page = movies_total_pages
                directed_movies, movies_total = service.director_movies_by_director_id(
                    int(selected_director_id),
                    page=movies_page,
                    page_size=default_page_size,
                )
            if directed_movies:
                selected_director_name = str(directed_movies[0]["director_name"])
            else:
                for item in items:
                    if str(item["director_id"]) == selected_director_id:
                        selected_director_name = str(item["full_name"])
                        break
        elif selected_director_id:
            flash("导演参数无效。", "error")
        return render_template(
            "directors.html",
            items=items,
            total=total,
            page_size=default_page_size,
            current_page=page,
            total_pages=total_pages,
            selected_director_id=selected_director_id,
            selected_director_name=selected_director_name,
            directed_movies=directed_movies,
            movies_page=movies_page,
            movies_total=movies_total,
            movies_total_pages=movies_total_pages,
        )

    @app.post("/directors/<int:director_id>/delete")
    @admin_required
    def delete_director(director_id: int) -> str:
        try:
            ok, message = service.delete_director_safe(director_id)
            flash(message, "success" if ok else "error")
        except Error as error:
            flash(service.format_error(error), "error")
        return redirect(url_for("directors"))

    @app.route("/companies", methods=["GET", "POST"])
    def companies() -> str:
        page = normalize_page(request.args.get("page"))
        selected_company_code = request.args.get("company_code", "").strip()
        movies_page = normalize_page(request.args.get("movies_page"))
        released_movies: list[dict[str, str | int]] = []
        movies_total = 0
        movies_total_pages = 0
        selected_company_name = ""
        if request.method == "POST":
            if session.get("role") != "admin":
                flash("需要管理员权限。", "error")
                return redirect(
                    url_for(
                        "companies",
                        page=page,
                        company_code=selected_company_code,
                        movies_page=movies_page,
                    )
                )
            try:
                service.add_company(
                    company_code=request.form["company_code"].strip(),
                    name=request.form["name"].strip(),
                    city=request.form["city"].strip(),
                )
                flash("出品公司已新增。", "success")
                return redirect(
                    url_for(
                        "companies",
                        page=page,
                        company_code=selected_company_code,
                        movies_page=movies_page,
                    )
                )
            except Error as error:
                flash(service.format_error(error), "error")
        items, total = service.list_companies(page=page, page_size=default_page_size)
        total_pages = (total + default_page_size - 1) // default_page_size
        if total_pages > 0 and page > total_pages:
            page = total_pages
            items, total = service.list_companies(page=page, page_size=default_page_size)
        if selected_company_code:
            released_movies, movies_total = service.company_movies_by_company_code(
                selected_company_code,
                page=movies_page,
                page_size=default_page_size,
            )
            movies_total_pages = (movies_total + default_page_size - 1) // default_page_size
            if movies_total_pages > 0 and movies_page > movies_total_pages:
                movies_page = movies_total_pages
                released_movies, movies_total = service.company_movies_by_company_code(
                    selected_company_code,
                    page=movies_page,
                    page_size=default_page_size,
                )
            if released_movies:
                selected_company_name = str(released_movies[0]["company_name"])
            else:
                for item in items:
                    if str(item["company_code"]) == selected_company_code:
                        selected_company_name = str(item["name"])
                        break
        return render_template(
            "companies.html",
            items=items,
            total=total,
            page_size=default_page_size,
            current_page=page,
            total_pages=total_pages,
            selected_company_code=selected_company_code,
            selected_company_name=selected_company_name,
            released_movies=released_movies,
            movies_page=movies_page,
            movies_total=movies_total,
            movies_total_pages=movies_total_pages,
        )

    @app.post("/companies/<company_code>/delete")
    @admin_required
    def delete_company(company_code: str) -> str:
        try:
            ok, message = service.delete_company_safe(company_code)
            flash(message, "success" if ok else "error")
        except Error as error:
            flash(service.format_error(error), "error")
        return redirect(url_for("companies"))

    @app.route("/genres", methods=["GET", "POST"])
    def genres() -> str:
        page = normalize_page(request.args.get("page"))
        selected_genre_id = request.args.get("genre_id", "").strip()
        movies_page = normalize_page(request.args.get("movies_page"))
        genre_movies: list[dict[str, str | int]] = []
        movies_total = 0
        movies_total_pages = 0
        selected_genre_name = ""
        if request.method == "POST":
            if session.get("role") != "admin":
                flash("需要管理员权限。", "error")
                return redirect(url_for("genres", page=page, genre_id=selected_genre_id, movies_page=movies_page))
            try:
                service.add_genre(request.form["genre_name"].strip())
                flash("电影类别已新增。", "success")
                return redirect(
                    url_for("genres", page=page, genre_id=selected_genre_id, movies_page=movies_page)
                )
            except Error as error:
                flash(service.format_error(error), "error")
        items, total = service.list_genres(page=page, page_size=default_page_size)
        total_pages = (total + default_page_size - 1) // default_page_size
        if total_pages > 0 and page > total_pages:
            page = total_pages
            items, total = service.list_genres(page=page, page_size=default_page_size)
        if selected_genre_id.isdigit():
            genre_movies, movies_total = service.genre_movies_by_genre_id(
                int(selected_genre_id),
                page=movies_page,
                page_size=default_page_size,
            )
            movies_total_pages = (movies_total + default_page_size - 1) // default_page_size
            if movies_total_pages > 0 and movies_page > movies_total_pages:
                movies_page = movies_total_pages
                genre_movies, movies_total = service.genre_movies_by_genre_id(
                    int(selected_genre_id),
                    page=movies_page,
                    page_size=default_page_size,
                )
            if genre_movies:
                selected_genre_name = str(genre_movies[0]["genre_name"])
            else:
                for item in items:
                    if str(item["genre_id"]) == selected_genre_id:
                        selected_genre_name = str(item["genre_name"])
                        break
        elif selected_genre_id:
            flash("类别参数无效。", "error")
        return render_template(
            "genres.html",
            items=items,
            total=total,
            page_size=default_page_size,
            current_page=page,
            total_pages=total_pages,
            selected_genre_id=selected_genre_id,
            selected_genre_name=selected_genre_name,
            genre_movies=genre_movies,
            movies_page=movies_page,
            movies_total=movies_total,
            movies_total_pages=movies_total_pages,
        )

    @app.post("/genres/<int:genre_id>/delete")
    @admin_required
    def delete_genre(genre_id: int) -> str:
        try:
            ok, message = service.delete_genre_safe(genre_id)
            flash(message, "success" if ok else "error")
        except Error as error:
            flash(service.format_error(error), "error")
        return redirect(url_for("genres"))

    @app.route("/ingestion", methods=["GET", "POST"])
    @admin_required
    def ingestion() -> str:
        results: list[dict[str, str]] = []
        query = ""
        source = "douban"
        batch_mode = False

        if request.method == "POST":
            action = request.form.get("action", "search")
            source = request.form.get("source", "douban")
            query = request.form.get("query", "").strip()
            batch_mode = request.form.get("batch_mode") == "1"
            try:
                if action == "search":
                    results = ingestion_service.search(source, query)
                    if not results:
                        flash("未查询到匹配影片，可以尝试切换数据源或调整关键词。", "error")
                elif action == "import":
                    external_id = request.form.get("external_id", "").strip()
                    detail = ingestion_service.fetch_detail(source, external_id)
                    imported = service.import_external_movie(detail)
                    if imported:
                        flash(f"?? {source.upper()} ?????{detail['title']}", "success")
                    else:
                        flash("????????????", "error")
                elif action == "batch_import":
                    selected_ids = request.form.getlist("selected_external_id")
                    if not selected_ids:
                        flash("请先勾选要导入的影片。", "error")
                    elif source != "tmdb":
                        flash("批量导入目前仅对 TMDb 搜索结果启用。", "error")
                    else:
                        imported, skipped = service.batch_import_tmdb_movies(selected_ids)
                        flash(f"批量导入完成：成功 {imported} 条，跳过 {skipped} 条。", "success")
                else:
                    flash("未知操作。", "error")
            except Exception as error:  # noqa: BLE001 - feedback should reach UI
                flash(str(error), "error")

        return render_template(
            "ingestion.html",
            results=results,
            query=query,
            source=source,
            batch_mode=batch_mode,
            sources=ingestion_service.available_sources(),
        )

    @app.route("/queries/actor-movies", methods=["GET"])
    def query_actor_movies() -> str:
        actor_name = request.args.get("actor_name", "").strip()
        query_page = normalize_page(request.args.get("page"))
        return redirect(
            url_for(
                "actors",
                actor_name=actor_name,
                query_page=query_page,
            )
        )

    @app.route("/queries/company-movies", methods=["GET", "POST"])
    def query_company_movies() -> str:
        company_keyword = ""
        results: list[dict[str, str | int]] = []
        if request.method == "POST":
            company_keyword = request.form.get("company_keyword", "").strip()
            if company_keyword:
                results = service.company_released_movies(company_keyword)
            else:
                flash("请输入公司编号或公司名称后再查询。", "error")
        return render_template(
            "query_company_movies.html",
            company_keyword=company_keyword,
            results=results,
        )

    @app.route("/queries/role-movies", methods=["GET"])
    def query_role_movies() -> str:
        role_keyword = request.args.get("role_keyword", "").strip()
        current_page = normalize_page(request.args.get("page"))
        page_size = default_page_size
        results: list[dict[str, str | int]] = []
        total = 0
        total_pages = 0
        if role_keyword:
            results, total = service.role_movies_by_role_name(
                role_keyword,
                page=current_page,
                page_size=page_size,
            )
            total_pages = (total + page_size - 1) // page_size
            if total_pages > 0 and current_page > total_pages:
                current_page = total_pages
                results, total = service.role_movies_by_role_name(
                    role_keyword,
                    page=current_page,
                    page_size=page_size,
                )
        elif request.args.get("page"):
            flash("请输入角色名后再查询。", "error")
        return render_template(
            "query_role_movies.html",
            role_keyword=role_keyword,
            results=results,
            page_size=page_size,
            current_page=current_page,
            total=total,
            total_pages=total_pages,
        )

    @app.route("/queries/narration-movies", methods=["GET"])
    def query_narration_movies() -> str:
        narration_keyword = request.args.get("narration_keyword", "").strip()
        current_page = normalize_page(request.args.get("page"))
        page_size = default_page_size
        results: list[dict[str, str | int]] = []
        total = 0
        total_pages = 0
        if narration_keyword:
            results, total = service.movies_by_narration_keyword(
                narration_keyword,
                page=current_page,
                page_size=page_size,
            )
            total_pages = (total + page_size - 1) // page_size
            if total_pages > 0 and current_page > total_pages:
                current_page = total_pages
                results, total = service.movies_by_narration_keyword(
                    narration_keyword,
                    page=current_page,
                    page_size=page_size,
                )
        elif request.args.get("page"):
            flash("请输入旁白关键词后再查询。", "error")
        return render_template(
            "query_narration_movies.html",
            narration_keyword=narration_keyword,
            results=results,
            page_size=page_size,
            current_page=current_page,
            total=total,
            total_pages=total_pages,
        )

    return app
