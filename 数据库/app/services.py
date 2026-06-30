from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Iterable

from mysql.connector import Error
from werkzeug.security import check_password_hash, generate_password_hash

from app.config import AppConfig
from app.db import get_connection, run_sql_file


UNKNOWN_DATE = "1900-01-01"


class MovieDatabaseService:
    def __init__(self, config: AppConfig, project_root: Path) -> None:
        self.config = config
        self.project_root = project_root

    def initialize_database(self) -> None:
        schema_path = self.project_root / "sql" / "01_schema.sql"
        seed_path = self.project_root / "sql" / "02_seed.sql"

        with get_connection(self.config, include_database=False) as connection:
            run_sql_file(connection, schema_path)

        with get_connection(self.config, include_database=True) as connection:
            run_sql_file(connection, seed_path)

    def fetch_all(self, query: str, params: tuple[Any, ...] = ()) -> list[dict[str, Any]]:
        with get_connection(self.config, include_database=True) as connection:
            cursor = connection.cursor(dictionary=True)
            try:
                cursor.execute(query, params)
                return list(cursor.fetchall())
            finally:
                cursor.close()

    def fetch_one(self, query: str, params: tuple[Any, ...] = ()) -> dict[str, Any] | None:
        rows = self.fetch_all(query, params)
        return rows[0] if rows else None

    def execute(self, query: str, params: tuple[Any, ...] = ()) -> int:
        with get_connection(self.config, include_database=True) as connection:
            cursor = connection.cursor()
            try:
                cursor.execute(query, params)
                connection.commit()
                return cursor.rowcount
            finally:
                cursor.close()

    def list_movies(self, search_query: str = "", limit: int | None = None) -> list[dict[str, Any]]:
        search = f"%{search_query.strip()}%"
        sql = """
            SELECT m.movie_code, m.title, m.release_year, m.duration_minutes,
                   m.poster_url, pc.name AS production_company
            FROM movies AS m
            JOIN production_companies AS pc
              ON m.production_company_id = pc.company_id
            WHERE (%s = '' OR m.title LIKE %s OR m.movie_code LIKE %s)
            ORDER BY m.release_year DESC, m.title ASC
        """
        params: tuple[Any, ...] = (search_query.strip(), search, search)
        if limit is not None:
            sql += " LIMIT %s"
            params = params + (limit,)
        return self.fetch_all(sql, params)

    def list_actors(self, *, page: int = 1, page_size: int = 20) -> tuple[list[dict[str, Any]], int]:
        safe_page = max(page, 1)
        safe_page_size = max(page_size, 1)
        offset = (safe_page - 1) * safe_page_size
        total_result = self.fetch_one("SELECT COUNT(*) AS total FROM actors")
        total = int(total_result["total"]) if total_result else 0
        rows = self.fetch_all(
            """
            SELECT actor_id, full_name, birth_date
            FROM actors
            ORDER BY actor_id ASC
            LIMIT %s OFFSET %s
            """,
            (safe_page_size, offset),
        )
        return rows, total

    def list_actors_all(self) -> list[dict[str, Any]]:
        return self.fetch_all(
            """
            SELECT actor_id, full_name, birth_date
            FROM actors
            ORDER BY actor_id ASC
            """
        )

    def list_directors(self, *, page: int = 1, page_size: int = 20) -> tuple[list[dict[str, Any]], int]:
        safe_page = max(page, 1)
        safe_page_size = max(page_size, 1)
        offset = (safe_page - 1) * safe_page_size
        total_result = self.fetch_one("SELECT COUNT(*) AS total FROM directors")
        total = int(total_result["total"]) if total_result else 0
        rows = self.fetch_all(
            """
            SELECT director_id, full_name, birth_date
            FROM directors
            ORDER BY director_id ASC
            LIMIT %s OFFSET %s
            """,
            (safe_page_size, offset),
        )
        return rows, total

    def list_directors_all(self) -> list[dict[str, Any]]:
        return self.fetch_all(
            """
            SELECT director_id, full_name, birth_date
            FROM directors
            ORDER BY director_id ASC
            """
        )

    def list_companies(self, *, page: int = 1, page_size: int = 20) -> tuple[list[dict[str, Any]], int]:
        safe_page = max(page, 1)
        safe_page_size = max(page_size, 1)
        offset = (safe_page - 1) * safe_page_size
        total_result = self.fetch_one("SELECT COUNT(*) AS total FROM production_companies")
        total = int(total_result["total"]) if total_result else 0
        rows = self.fetch_all(
            """
            SELECT company_code, name, city
            FROM production_companies
            ORDER BY company_id ASC
            LIMIT %s OFFSET %s
            """,
            (safe_page_size, offset),
        )
        return rows, total

    def list_companies_all(self) -> list[dict[str, Any]]:
        return self.fetch_all(
            """
            SELECT company_code, name, city
            FROM production_companies
            ORDER BY company_id ASC
            """
        )

    def list_genres(self, *, page: int = 1, page_size: int = 20) -> tuple[list[dict[str, Any]], int]:
        safe_page = max(page, 1)
        safe_page_size = max(page_size, 1)
        offset = (safe_page - 1) * safe_page_size
        total_result = self.fetch_one("SELECT COUNT(*) AS total FROM genres")
        total = int(total_result["total"]) if total_result else 0
        rows = self.fetch_all(
            """
            SELECT genre_id, genre_name
            FROM genres
            ORDER BY genre_id ASC
            LIMIT %s OFFSET %s
            """,
            (safe_page_size, offset),
        )
        return rows, total

    def list_genres_all(self) -> list[dict[str, Any]]:
        return self.fetch_all(
            """
            SELECT genre_id, genre_name
            FROM genres
            ORDER BY genre_id ASC
            """
        )

    def list_companies_brief(self, *, limit: int = 5) -> list[dict[str, Any]]:
        return self.fetch_all(
            """
            SELECT company_code, name, city
            FROM production_companies
            ORDER BY company_id ASC
            LIMIT %s
            """,
            (limit,),
        )

    def dashboard_snapshot(self) -> dict[str, Any]:
        return {
            "counts": self.dashboard_counts(),
            "recent_movies": self.list_movies(limit=6),
            "companies": self.list_companies_brief(limit=5),
        }

    def database_schema_overview(self) -> list[dict[str, Any]]:
        table_rows = self.fetch_all(
            """
            SELECT
                table_name AS table_name,
                table_comment AS table_comment
            FROM information_schema.tables
            WHERE table_schema = %s
              AND table_type = 'BASE TABLE'
            ORDER BY table_name ASC
            """,
            (self.config.database,),
        )
        column_rows = self.fetch_all(
            """
            SELECT
                table_name AS table_name,
                column_name AS column_name,
                column_type AS column_type,
                is_nullable AS is_nullable,
                column_key AS column_key,
                extra AS extra,
                column_comment AS column_comment,
                ordinal_position AS ordinal_position
            FROM information_schema.columns
            WHERE table_schema = %s
            ORDER BY table_name ASC, ordinal_position ASC
            """,
            (self.config.database,),
        )
        key_rows = self.fetch_all(
            """
            SELECT
                k.table_name AS table_name,
                k.column_name AS column_name,
                GROUP_CONCAT(
                    DISTINCT CONCAT(tc.constraint_type, ' ', k.constraint_name)
                    ORDER BY tc.constraint_type, k.constraint_name
                    SEPARATOR ' · '
                ) AS constraint_summary
            FROM information_schema.key_column_usage AS k
            JOIN information_schema.table_constraints AS tc
              ON tc.constraint_schema = k.constraint_schema
             AND tc.table_name = k.table_name
             AND tc.constraint_name = k.constraint_name
            WHERE k.constraint_schema = %s
            GROUP BY k.table_name, k.column_name
            """,
            (self.config.database,),
        )
        index_rows = self.fetch_all(
            """
            SELECT
                table_name AS table_name,
                column_name AS column_name,
                GROUP_CONCAT(
                    DISTINCT CONCAT(
                        CASE WHEN non_unique = 0 THEN 'UNIQUE ' ELSE 'KEY ' END,
                        index_name
                    )
                    ORDER BY index_name
                    SEPARATOR ' · '
                ) AS index_summary
            FROM information_schema.statistics
            WHERE table_schema = %s
            GROUP BY table_name, column_name
            """,
            (self.config.database,),
        )

        key_map = {
            (str(row.get("table_name", "")), str(row.get("column_name", ""))): row.get("constraint_summary", "")
            for row in key_rows
        }
        index_map = {
            (str(row.get("table_name", "")), str(row.get("column_name", ""))): row.get("index_summary", "")
            for row in index_rows
        }

        columns_by_table: dict[str, list[dict[str, Any]]] = {}
        for row in column_rows:
            table_name = str(row.get("table_name", ""))
            column_name = str(row.get("column_name", ""))
            key_items: list[str] = []
            constraint_summary = key_map.get((table_name, column_name), "")
            index_summary = index_map.get((table_name, column_name), "")
            if constraint_summary:
                key_items.append(constraint_summary)
            if index_summary:
                key_items.append(index_summary)
            if not key_items and row.get("column_key"):
                key_items.append(str(row["column_key"]))
            key_summary = " · ".join(item for item in key_items if item)
            columns_by_table.setdefault(table_name, []).append(
                {
                    "column_name": column_name,
                    "column_type": row.get("column_type", ""),
                    "is_nullable": row.get("is_nullable", ""),
                    "key_summary": key_summary or "—",
                    "column_comment": row.get("column_comment") or "—",
                    "extra": row.get("extra") or "",
                }
            )

        return [
            {
                "table_name": row.get("table_name", ""),
                "table_comment": row.get("table_comment") or "—",
                "columns": columns_by_table.get(str(row.get("table_name", "")), []),
            }
            for row in table_rows
        ]

    def movie_detail_view(self, movie_code: str) -> dict[str, Any] | None:
        movie = self.fetch_one(
            """
            SELECT
                m.movie_id,
                m.movie_code,
                m.title,
                m.release_year,
                m.duration_minutes,
                m.synopsis,
                m.poster_url,
                pc.company_code,
                pc.name AS production_company,
                GROUP_CONCAT(DISTINCT g.genre_name ORDER BY g.genre_name SEPARATOR ' / ') AS genres,
                GROUP_CONCAT(DISTINCT d.full_name ORDER BY d.full_name SEPARATOR ' / ') AS directors
            FROM movies AS m
            JOIN production_companies AS pc
              ON m.production_company_id = pc.company_id
            LEFT JOIN movie_genres AS mg
              ON m.movie_id = mg.movie_id
            LEFT JOIN genres AS g
              ON mg.genre_id = g.genre_id
            LEFT JOIN movie_directors AS md
              ON m.movie_id = md.movie_id
            LEFT JOIN directors AS d
              ON md.director_id = d.director_id
            WHERE m.movie_code = %s
            GROUP BY
                m.movie_id, m.movie_code, m.title, m.release_year,
                m.duration_minutes, m.synopsis, m.poster_url, pc.company_code, pc.name
            """,
            (movie_code,),
        )
        if not movie:
            return None

        roles = self.fetch_all(
            """
            SELECT a.full_name AS actor_name, r.role_name, r.billing_order
            FROM roles AS r
            JOIN movies AS m
              ON r.movie_id = m.movie_id
            JOIN actors AS a
              ON r.actor_id = a.actor_id
            WHERE m.movie_code = %s
            ORDER BY r.billing_order ASC, a.full_name ASC
            """,
            (movie_code,),
        )
        narrations = self.fetch_all(
            """
            SELECT n.sequence_no, a.full_name AS narrator, n.content
            FROM narrations AS n
            JOIN movies AS m
              ON n.movie_id = m.movie_id
            JOIN actors AS a
              ON n.actor_id = a.actor_id
            WHERE m.movie_code = %s
            ORDER BY n.sequence_no ASC
            """,
            (movie_code,),
        )
        return {"movie": movie, "roles": roles, "narrations": narrations}

    def add_company(self, company_code: str, name: str, city: str) -> int:
        return self.execute(
            """
            INSERT INTO production_companies (company_code, name, city)
            VALUES (%s, %s, %s)
            """,
            (company_code, name, city),
        )

    def add_actor(self, full_name: str, birth_date: str) -> int:
        return self.execute(
            """
            INSERT INTO actors (full_name, birth_date)
            VALUES (%s, %s)
            """,
            (full_name, birth_date),
        )

    def add_director(self, full_name: str, birth_date: str) -> int:
        return self.execute(
            """
            INSERT INTO directors (full_name, birth_date)
            VALUES (%s, %s)
            """,
            (full_name, birth_date),
        )

    def add_genre(self, genre_name: str) -> int:
        return self.execute(
            """
            INSERT INTO genres (genre_name)
            VALUES (%s)
            """,
            (genre_name,),
        )

    def add_movie(
        self,
        movie_code: str,
        title: str,
        release_year: int,
        duration_minutes: int,
        company_code: str,
        synopsis: str,
        poster_url: str | None = None,
    ) -> int:
        return self.add_movie_with_relations(
            movie_code=movie_code,
            title=title,
            release_year=release_year,
            duration_minutes=duration_minutes,
            company_code=company_code,
            synopsis=synopsis,
            poster_url=poster_url,
            genre_names=[],
            director_names=[],
        )

    def add_movie_with_relations(
        self,
        movie_code: str,
        title: str,
        release_year: int,
        duration_minutes: int,
        company_code: str,
        synopsis: str,
        poster_url: str | None = None,
        genre_names: Iterable[str] = (),
        director_names: Iterable[str] = (),
    ) -> int:
        with get_connection(self.config, include_database=True) as connection:
            cursor = connection.cursor()
            try:
                cursor.execute(
                    "SELECT company_id FROM production_companies WHERE company_code = %s",
                    (company_code,),
                )
                company_row = cursor.fetchone()
                if not company_row:
                    return 0
                company_id = company_row[0]
                cursor.execute(
                    """
                    INSERT INTO movies (
                        movie_code, title, release_year, duration_minutes,
                        production_company_id, synopsis, poster_url
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s)
                    """,
                    (
                        movie_code,
                        title,
                        release_year,
                        duration_minutes,
                        company_id,
                        synopsis,
                        (poster_url or "").strip() or None,
                    ),
                )
                movie_id = cursor.lastrowid
                for genre_name in self._clean_values(genre_names):
                    genre_id = self._ensure_genre(cursor, genre_name)
                    cursor.execute(
                        """
                        INSERT IGNORE INTO movie_genres (movie_id, genre_id)
                        VALUES (%s, %s)
                        """,
                        (movie_id, genre_id),
                    )
                for director_name in self._clean_values(director_names):
                    director_id = self._ensure_director(cursor, director_name, UNKNOWN_DATE)
                    cursor.execute(
                        """
                        INSERT IGNORE INTO movie_directors (movie_id, director_id)
                        VALUES (%s, %s)
                        """,
                        (movie_id, director_id),
                    )
                connection.commit()
                return 1
            finally:
                cursor.close()

    def update_movie(self, movie_code: str, duration_minutes: int, synopsis: str) -> int:
        return self.execute(
            """
            UPDATE movies
            SET duration_minutes = %s,
                synopsis = %s
            WHERE movie_code = %s
            """,
            (duration_minutes, synopsis, movie_code),
        )

    def delete_movie(self, movie_code: str) -> int:
        return self.execute(
            """
            DELETE FROM movies
            WHERE movie_code = %s
            """,
            (movie_code,),
        )

    def delete_actor_safe(self, actor_id: int) -> tuple[bool, str]:
        actor = self.fetch_one(
            """
            SELECT actor_id, full_name
            FROM actors
            WHERE actor_id = %s
            """,
            (actor_id,),
        )
        if not actor:
            return False, "未找到需要删除的演员。"

        role_refs = self.fetch_one(
            "SELECT COUNT(*) AS total FROM roles WHERE actor_id = %s",
            (actor_id,),
        )["total"]
        narration_refs = self.fetch_one(
            "SELECT COUNT(*) AS total FROM narrations WHERE actor_id = %s",
            (actor_id,),
        )["total"]
        if role_refs or narration_refs:
            return (
                False,
                f"演员 {actor['full_name']} 已关联角色或旁白记录，不能直接删除。",
            )

        deleted = self.execute("DELETE FROM actors WHERE actor_id = %s", (actor_id,))
        if deleted:
            return True, f"演员 {actor['full_name']} 已删除。"
        return False, "演员删除失败。"

    def delete_director_safe(self, director_id: int) -> tuple[bool, str]:
        director = self.fetch_one(
            """
            SELECT director_id, full_name
            FROM directors
            WHERE director_id = %s
            """,
            (director_id,),
        )
        if not director:
            return False, "未找到需要删除的导演。"

        movie_refs = self.fetch_one(
            "SELECT COUNT(*) AS total FROM movie_directors WHERE director_id = %s",
            (director_id,),
        )["total"]
        if movie_refs:
            return False, f"导演 {director['full_name']} 已关联电影，不能直接删除。"

        deleted = self.execute("DELETE FROM directors WHERE director_id = %s", (director_id,))
        if deleted:
            return True, f"导演 {director['full_name']} 已删除。"
        return False, "导演删除失败。"

    def delete_company_safe(self, company_code: str) -> tuple[bool, str]:
        company = self.fetch_one(
            """
            SELECT company_id, company_code, name
            FROM production_companies
            WHERE company_code = %s
            """,
            (company_code,),
        )
        if not company:
            return False, "未找到需要删除的出品公司。"

        movie_refs = self.fetch_one(
            "SELECT COUNT(*) AS total FROM movies WHERE production_company_id = %s",
            (company["company_id"],),
        )["total"]
        if movie_refs:
            return False, f"公司 {company['name']} 已被电影引用，不能直接删除。"

        deleted = self.execute(
            "DELETE FROM production_companies WHERE company_code = %s",
            (company_code,),
        )
        if deleted:
            return True, f"公司 {company['name']} 已删除。"
        return False, "出品公司删除失败。"

    def delete_genre_safe(self, genre_id: int) -> tuple[bool, str]:
        genre = self.fetch_one(
            """
            SELECT genre_id, genre_name
            FROM genres
            WHERE genre_id = %s
            """,
            (genre_id,),
        )
        if not genre:
            return False, "未找到需要删除的类别。"

        movie_refs = self.fetch_one(
            "SELECT COUNT(*) AS total FROM movie_genres WHERE genre_id = %s",
            (genre_id,),
        )["total"]
        if movie_refs:
            return False, f"类别 {genre['genre_name']} 已绑定电影，不能直接删除。"

        deleted = self.execute("DELETE FROM genres WHERE genre_id = %s", (genre_id,))
        if deleted:
            return True, f"类别 {genre['genre_name']} 已删除。"
        return False, "类别删除失败。"

    def attach_genre(self, movie_code: str, genre_name: str) -> int:
        return self.execute(
            """
            INSERT INTO movie_genres (movie_id, genre_id)
            SELECT m.movie_id, g.genre_id
            FROM movies AS m
            JOIN genres AS g
              ON g.genre_name = %s
            WHERE m.movie_code = %s
            """,
            (genre_name, movie_code),
        )

    def attach_director(self, movie_code: str, director_name: str) -> int:
        return self.execute(
            """
            INSERT INTO movie_directors (movie_id, director_id)
            SELECT m.movie_id, d.director_id
            FROM movies AS m
            JOIN directors AS d
              ON d.full_name = %s
            WHERE m.movie_code = %s
            """,
            (director_name, movie_code),
        )

    def add_role(self, movie_code: str, actor_name: str, role_name: str, billing_order: int | None) -> int:
        return self.execute(
            """
            INSERT INTO roles (movie_id, actor_id, role_name, billing_order)
            SELECT m.movie_id, a.actor_id, %s, %s
            FROM movies AS m
            JOIN actors AS a
              ON a.full_name = %s
            WHERE m.movie_code = %s
            """,
            (role_name, billing_order, actor_name, movie_code),
        )

    def add_narration(self, movie_code: str, actor_name: str, sequence_no: int, content: str) -> int:
        return self.execute(
            """
            INSERT INTO narrations (movie_id, actor_id, sequence_no, content)
            SELECT m.movie_id, a.actor_id, %s, %s
            FROM movies AS m
            JOIN actors AS a
              ON a.full_name = %s
            WHERE m.movie_code = %s
            """,
            (sequence_no, content, actor_name, movie_code),
        )

    def movie_details(self, movie_code: str) -> list[dict[str, Any]]:
        detail = self.movie_detail_view(movie_code)
        return [detail["movie"]] if detail else []

    def actor_filmography(self, actor_name: str) -> list[dict[str, Any]]:
        return self.fetch_all(
            """
            SELECT a.full_name AS actor_name, m.title AS movie_title,
                   GROUP_CONCAT(DISTINCT r.role_name ORDER BY r.role_name SEPARATOR ' / ') AS role_names,
                   GROUP_CONCAT(DISTINCT r.billing_order ORDER BY r.billing_order SEPARATOR ' / ') AS billing_orders
            FROM roles AS r
            JOIN actors AS a
              ON r.actor_id = a.actor_id
            JOIN movies AS m
              ON r.movie_id = m.movie_id
            WHERE a.full_name = %s
            GROUP BY a.full_name, m.title, m.release_year
            ORDER BY m.release_year DESC, m.title ASC
            """,
            (actor_name,),
        )

    def actor_participated_movies(
        self,
        actor_name: str,
        *,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[dict[str, Any]], int]:
        safe_page = max(page, 1)
        safe_page_size = max(page_size, 1)
        offset = (safe_page - 1) * safe_page_size
        total_result = self.fetch_one(
            """
            SELECT COUNT(*) AS total
            FROM (
                SELECT am.actor_id, am.movie_id
                FROM (
                    SELECT actor_id, movie_id FROM roles
                    UNION
                    SELECT actor_id, movie_id FROM narrations
                ) AS am
                JOIN actors AS a
                  ON a.actor_id = am.actor_id
                WHERE a.full_name = %s
                GROUP BY am.actor_id, am.movie_id
            ) AS actor_movies
            """,
            (actor_name,),
        )
        total = int(total_result["total"]) if total_result else 0

        rows = self.fetch_all(
            """
            SELECT
                a.full_name AS actor_name,
                m.movie_code,
                m.title AS movie_title,
                m.release_year,
                GROUP_CONCAT(DISTINCT r.role_name ORDER BY r.billing_order SEPARATOR ' / ') AS role_names,
                CASE WHEN COUNT(DISTINCT n.narration_id) > 0 THEN '是' ELSE '否' END AS has_narration,
                GROUP_CONCAT(
                    DISTINCT CONCAT(
                        LPAD(n.sequence_no, 2, '0'),
                        '. ',
                        LEFT(n.content, 40)
                    )
                    ORDER BY n.sequence_no
                    SEPARATOR '；'
                ) AS narration_preview
            FROM actors AS a
            JOIN (
                SELECT actor_id, movie_id FROM roles
                UNION
                SELECT actor_id, movie_id FROM narrations
            ) AS am
              ON a.actor_id = am.actor_id
            JOIN movies AS m
              ON am.movie_id = m.movie_id
            LEFT JOIN roles AS r
              ON r.actor_id = am.actor_id
             AND r.movie_id = am.movie_id
            LEFT JOIN narrations AS n
              ON n.actor_id = am.actor_id
             AND n.movie_id = am.movie_id
            WHERE a.full_name = %s
            GROUP BY a.full_name, m.movie_code, m.title, m.release_year
            ORDER BY m.release_year DESC, m.title ASC
            LIMIT %s OFFSET %s
            """,
            (actor_name, safe_page_size, offset),
        )
        return rows, total

    def director_movies(self, director_name: str) -> list[dict[str, Any]]:
        return self.fetch_all(
            """
            SELECT d.full_name AS director_name, m.title AS movie_title, m.release_year
            FROM movie_directors AS md
            JOIN directors AS d
              ON md.director_id = d.director_id
            JOIN movies AS m
              ON md.movie_id = m.movie_id
            WHERE d.full_name = %s
            ORDER BY m.release_year ASC
            """,
            (director_name,),
        )

    def director_movies_by_director_id(
        self,
        director_id: int,
        *,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[dict[str, Any]], int]:
        safe_page = max(page, 1)
        safe_page_size = max(page_size, 1)
        offset = (safe_page - 1) * safe_page_size
        total_result = self.fetch_one(
            """
            SELECT COUNT(*) AS total
            FROM movie_directors
            WHERE director_id = %s
            """,
            (director_id,),
        )
        total = int(total_result["total"]) if total_result else 0
        rows = self.fetch_all(
            """
            SELECT
                d.director_id,
                d.full_name AS director_name,
                m.movie_code,
                m.title AS movie_title,
                m.release_year,
                m.duration_minutes
            FROM movie_directors AS md
            JOIN directors AS d
              ON md.director_id = d.director_id
            JOIN movies AS m
              ON md.movie_id = m.movie_id
            WHERE d.director_id = %s
            ORDER BY m.release_year DESC, m.title ASC
            LIMIT %s OFFSET %s
            """,
            (director_id, safe_page_size, offset),
        )
        return rows, total

    def company_movies(self, company_code: str) -> list[dict[str, Any]]:
        return self.fetch_all(
            """
            SELECT pc.name AS company_name, m.title, m.release_year, m.duration_minutes
            FROM movies AS m
            JOIN production_companies AS pc
              ON m.production_company_id = pc.company_id
            WHERE pc.company_code = %s
            ORDER BY m.release_year ASC
            """,
            (company_code,),
        )

    def company_movies_by_company_code(
        self,
        company_code: str,
        *,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[dict[str, Any]], int]:
        safe_page = max(page, 1)
        safe_page_size = max(page_size, 1)
        offset = (safe_page - 1) * safe_page_size
        total_result = self.fetch_one(
            """
            SELECT COUNT(*) AS total
            FROM movies AS m
            JOIN production_companies AS pc
              ON m.production_company_id = pc.company_id
            WHERE pc.company_code = %s
            """,
            (company_code,),
        )
        total = int(total_result["total"]) if total_result else 0
        rows = self.fetch_all(
            """
            SELECT
                pc.company_code,
                pc.name AS company_name,
                m.movie_code,
                m.title AS movie_title,
                m.release_year,
                m.duration_minutes
            FROM movies AS m
            JOIN production_companies AS pc
              ON m.production_company_id = pc.company_id
            WHERE pc.company_code = %s
            ORDER BY m.release_year DESC, m.title ASC
            LIMIT %s OFFSET %s
            """,
            (company_code, safe_page_size, offset),
        )
        return rows, total

    def company_released_movies(self, company_keyword: str) -> list[dict[str, Any]]:
        keyword = company_keyword.strip()
        like_keyword = f"%{keyword}%"
        return self.fetch_all(
            """
            SELECT pc.company_code, pc.name AS company_name, m.title, m.release_year, m.duration_minutes
            FROM movies AS m
            JOIN production_companies AS pc
              ON m.production_company_id = pc.company_id
            WHERE pc.company_code = %s OR pc.name LIKE %s
            ORDER BY pc.name ASC, m.release_year ASC, m.title ASC
            """,
            (keyword, like_keyword),
        )

    def role_movies_by_role_name(
        self,
        role_keyword: str,
        *,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[dict[str, Any]], int]:
        keyword = role_keyword.strip()
        like_keyword = f"%{keyword}%"
        safe_page = max(page, 1)
        safe_page_size = max(page_size, 1)
        offset = (safe_page - 1) * safe_page_size
        total_result = self.fetch_one(
            """
            SELECT COUNT(*) AS total
            FROM roles
            WHERE role_name LIKE %s
            """,
            (like_keyword,),
        )
        total = int(total_result["total"]) if total_result else 0
        rows = self.fetch_all(
            """
            SELECT
                r.role_name,
                m.movie_code,
                m.title AS movie_title,
                m.release_year,
                a.actor_id,
                a.full_name AS actor_name,
                r.billing_order
            FROM roles AS r
            JOIN movies AS m
              ON r.movie_id = m.movie_id
            JOIN actors AS a
              ON r.actor_id = a.actor_id
            WHERE r.role_name LIKE %s
            ORDER BY r.role_name ASC, m.release_year DESC, m.title ASC, a.actor_id ASC
            LIMIT %s OFFSET %s
            """,
            (like_keyword, safe_page_size, offset),
        )
        return rows, total

    def movies_by_narration_keyword(
        self,
        narration_keyword: str,
        *,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[dict[str, Any]], int]:
        keyword = narration_keyword.strip()
        like_keyword = f"%{keyword}%"
        safe_page = max(page, 1)
        safe_page_size = max(page_size, 1)
        offset = (safe_page - 1) * safe_page_size
        total_result = self.fetch_one(
            """
            SELECT COUNT(*) AS total
            FROM narrations
            WHERE content LIKE %s
            """,
            (like_keyword,),
        )
        total = int(total_result["total"]) if total_result else 0
        rows = self.fetch_all(
            """
            SELECT
                m.movie_code,
                m.title AS movie_title,
                m.release_year,
                a.actor_id,
                a.full_name AS actor_name,
                n.sequence_no,
                n.content
            FROM narrations AS n
            JOIN movies AS m
              ON n.movie_id = m.movie_id
            JOIN actors AS a
              ON n.actor_id = a.actor_id
            WHERE n.content LIKE %s
            ORDER BY m.release_year DESC, m.title ASC, n.sequence_no ASC, a.actor_id ASC
            LIMIT %s OFFSET %s
            """,
            (like_keyword, safe_page_size, offset),
        )
        return rows, total

    def genre_movies(self, genre_name: str) -> list[dict[str, Any]]:
        return self.fetch_all(
            """
            SELECT g.genre_name, m.title, m.release_year
            FROM movie_genres AS mg
            JOIN genres AS g
              ON mg.genre_id = g.genre_id
            JOIN movies AS m
              ON mg.movie_id = m.movie_id
            WHERE g.genre_name = %s
            ORDER BY m.release_year DESC
            """,
            (genre_name,),
        )

    def genre_movies_by_genre_id(
        self,
        genre_id: int,
        *,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[dict[str, Any]], int]:
        safe_page = max(page, 1)
        safe_page_size = max(page_size, 1)
        offset = (safe_page - 1) * safe_page_size
        total_result = self.fetch_one(
            """
            SELECT COUNT(*) AS total
            FROM movie_genres AS mg
            WHERE mg.genre_id = %s
            """,
            (genre_id,),
        )
        total = int(total_result["total"]) if total_result else 0
        rows = self.fetch_all(
            """
            SELECT
                g.genre_id,
                g.genre_name,
                m.movie_code,
                m.title AS movie_title,
                m.release_year,
                m.duration_minutes
            FROM movie_genres AS mg
            JOIN genres AS g
              ON mg.genre_id = g.genre_id
            JOIN movies AS m
              ON mg.movie_id = m.movie_id
            WHERE g.genre_id = %s
            ORDER BY m.release_year DESC, m.title ASC
            LIMIT %s OFFSET %s
            """,
            (genre_id, safe_page_size, offset),
        )
        return rows, total

    def dashboard_counts(self) -> list[dict[str, Any]]:
        return self.fetch_all(
            """
            SELECT 'movies' AS item, COUNT(*) AS total FROM movies
            UNION ALL
            SELECT 'actors' AS item, COUNT(*) AS total FROM actors
            UNION ALL
            SELECT 'directors' AS item, COUNT(*) AS total FROM directors
            UNION ALL
            SELECT 'companies' AS item, COUNT(*) AS total FROM production_companies
            UNION ALL
            SELECT 'genres' AS item, COUNT(*) AS total FROM genres
            """
        )

    def import_external_movie(self, external_movie: dict[str, Any]) -> int:
        source = str(external_movie.get("source", "ext")).upper()
        external_id = str(external_movie.get("external_id", "")).strip()
        movie_code = str(
            external_movie.get("movie_code") or self._make_external_code(source, external_id, "MOV")
        ).strip()
        company_name = str(external_movie.get("company_name") or "Unknown Studio").strip()
        company_city = str(external_movie.get("company_city") or "Unknown").strip()
        company_code = str(
            external_movie.get("company_code") or self._make_external_code(source, company_name, "PC")
        ).strip()

        with get_connection(self.config, include_database=True) as connection:
            cursor = connection.cursor()
            try:
                cursor.execute("SELECT movie_id, poster_url FROM movies WHERE movie_code = %s", (movie_code,))
                existing_movie = cursor.fetchone()
                if existing_movie:
                    poster_url = str(external_movie.get("poster") or external_movie.get("poster_url") or "").strip() or None
                    if poster_url and not existing_movie[1]:
                        cursor.execute(
                            """
                            UPDATE movies
                            SET poster_url = %s
                            WHERE movie_code = %s
                              AND (poster_url IS NULL OR poster_url = '')
                            """,
                            (poster_url, movie_code),
                        )
                        connection.commit()
                        return 1 if cursor.rowcount else 0
                    return 0

                company_id = self._ensure_company(cursor, company_code, company_name, company_city)
                cursor.execute(
                    """
                    INSERT INTO movies (
                        movie_code, title, release_year, duration_minutes,
                        production_company_id, synopsis, poster_url
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s)
                    """,
                    (
                        movie_code,
                        external_movie["title"],
                        int(external_movie.get("release_year", 2000)),
                        int(external_movie.get("duration_minutes", 90)),
                        company_id,
                        str(external_movie.get("synopsis", "")),
                        str(external_movie.get("poster") or external_movie.get("poster_url") or "").strip() or None,
                    ),
                )
                movie_id = cursor.lastrowid

                for genre_name in self._clean_values(external_movie.get("genres", [])):
                    genre_id = self._ensure_genre(cursor, genre_name)
                    cursor.execute(
                        "INSERT IGNORE INTO movie_genres (movie_id, genre_id) VALUES (%s, %s)",
                        (movie_id, genre_id),
                    )

                for director in external_movie.get("directors", []):
                    if isinstance(director, dict):
                        name = director.get("name", "")
                        birth_date = director.get("birth_date", UNKNOWN_DATE)
                    else:
                        name = str(director)
                        birth_date = UNKNOWN_DATE
                    if not str(name).strip():
                        continue
                    director_id = self._ensure_director(cursor, str(name).strip(), str(birth_date or UNKNOWN_DATE))
                    cursor.execute(
                        "INSERT IGNORE INTO movie_directors (movie_id, director_id) VALUES (%s, %s)",
                        (movie_id, director_id),
                    )

                for index, actor in enumerate(external_movie.get("actors", []), start=1):
                    if isinstance(actor, dict):
                        name = actor.get("name", "")
                        birth_date = actor.get("birth_date", UNKNOWN_DATE)
                        character = actor.get("character", "")
                    else:
                        name = str(actor)
                        birth_date = UNKNOWN_DATE
                        character = ""
                    if not str(name).strip():
                        continue
                    actor_id = self._ensure_actor(cursor, str(name).strip(), str(birth_date or UNKNOWN_DATE))
                    role_entries: list[str] = []
                    if isinstance(actor, dict):
                        raw_roles = actor.get("roles")
                        if isinstance(raw_roles, list):
                            role_entries = [str(item).strip() for item in raw_roles if str(item).strip()]
                        elif raw_roles:
                            role_entries = [str(raw_roles).strip()]
                    if not role_entries and str(character).strip():
                        role_entries = [str(character).strip()]
                    if not role_entries:
                        role_entries = [f"角色{index}"]
                    for role_index, role_name in enumerate(role_entries, start=1):
                        cursor.execute(
                            """
                            INSERT INTO roles (movie_id, actor_id, role_name, billing_order)
                            VALUES (%s, %s, %s, %s)
                            """,
                            (movie_id, actor_id, role_name, min(index * 10 + role_index, 50)),
                        )

                narration_content = self._auto_narration_content(external_movie)
                if narration_content:
                    narrator_actor_id = self._first_actor_id_for_movie(cursor, movie_id)
                    if narrator_actor_id is None:
                        narrator_actor_id = self._ensure_actor(cursor, "????", UNKNOWN_DATE)
                    cursor.execute(
                        """
                        INSERT INTO narrations (movie_id, actor_id, sequence_no, content)
                        VALUES (%s, %s, %s, %s)
                        """,
                        (movie_id, narrator_actor_id, 1, narration_content),
                    )

                connection.commit()
                return 1
            finally:
                cursor.close()

    def update_movie_poster(self, movie_code: str, poster_url: str | None) -> int:
        return self.execute(
            """
            UPDATE movies
            SET poster_url = %s
            WHERE movie_code = %s
            """,
            ((poster_url or "").strip() or None, movie_code),
        )

    def backfill_movie_narrations(self, movie_code: str, content: str | None = None) -> int:
        with get_connection(self.config, include_database=True) as connection:
            cursor = connection.cursor()
            try:
                cursor.execute(
                    """
                    SELECT m.movie_id, m.synopsis
                    FROM movies AS m
                    WHERE m.movie_code = %s
                    """,
                    (movie_code,),
                )
                row = cursor.fetchone()
                if not row:
                    return 0
                movie_id = int(row[0])
                cursor.execute("SELECT COUNT(*) FROM narrations WHERE movie_id = %s", (movie_id,))
                if int(cursor.fetchone()[0]) > 0:
                    return 0
                narration_content = (content or str(row[1] or "")).strip()
                narration_content = self._normalize_narration_content(narration_content)
                if not narration_content:
                    narration_content = "???????????"
                narrator_actor_id = self._first_actor_id_for_movie(cursor, movie_id)
                if narrator_actor_id is None:
                    narrator_actor_id = self._ensure_actor(cursor, "????", UNKNOWN_DATE)
                cursor.execute(
                    """
                    INSERT INTO narrations (movie_id, actor_id, sequence_no, content)
                    VALUES (%s, %s, %s, %s)
                    """,
                    (movie_id, narrator_actor_id, 1, narration_content),
                )
                connection.commit()
                return 1
            finally:
                cursor.close()

    def backfill_tmdb_narrations(self) -> int:
        movies = self.fetch_all(
            """
            SELECT movie_code
            FROM movies
            WHERE movie_code LIKE 'MOVTM%%'
            ORDER BY movie_id ASC
            """
        )
        updated = 0
        for row in movies:
            updated += self.backfill_movie_narrations(str(row["movie_code"]))
        return updated

    @staticmethod
    def _normalize_narration_content(text: str) -> str:
        compact = " ".join(text.split()).strip()
        if len(compact) > 180:
            compact = compact[:180].rstrip('???? ') + '...'
        return compact

    def _auto_narration_content(self, external_movie: dict[str, Any]) -> str:
        synopsis = str(external_movie.get("synopsis") or "").strip()
        title = str(external_movie.get("title") or "??").strip()
        if synopsis:
            return self._normalize_narration_content(f"?????{synopsis}")
        genres = self._clean_values(external_movie.get("genres", []))
        if genres:
            return f"{title} ?? {' / '.join(genres)} ???"
        return f"{title} ?????????"

    def _first_actor_id_for_movie(self, cursor: Any, movie_id: int) -> int | None:
        cursor.execute(
            """
            SELECT actor_id
            FROM roles
            WHERE movie_id = %s
            ORDER BY billing_order ASC, role_id ASC
            LIMIT 1
            """,
            (movie_id,),
        )
        row = cursor.fetchone()
        return int(row[0]) if row else None
    def batch_import_tmdb_movies(self, external_ids: list[str]) -> tuple[int, int]:
        imported = 0
        skipped = 0
        from app.ingestion import ExternalMovieIngestionService

        ingestion = ExternalMovieIngestionService()
        for external_id in external_ids:
            external_id = str(external_id).strip()
            if not external_id:
                continue
            try:
                detail = ingestion.fetch_detail("tmdb", external_id)
                before = imported
                imported += self.import_external_movie(detail)
                if imported == before:
                    skipped += 1
            except Exception:
                skipped += 1
        return imported, skipped

    def get_account_by_username(self, username: str) -> dict[str, Any] | None:
        username = username.strip()
        if not username:
            return None
        return self.fetch_one(
            """
            SELECT account_id, username, password_hash, role
            FROM accounts
            WHERE username = %s
            """,
            (username,),
        )

    def get_account_by_id(self, account_id: int) -> dict[str, Any] | None:
        return self.fetch_one(
            """
            SELECT account_id, username, role
            FROM accounts
            WHERE account_id = %s
            """,
            (account_id,),
        )

    def create_user_account(self, username: str, password_plain: str) -> tuple[bool, str]:
        username = username.strip()
        if not username or len(username) > 64:
            return False, "用户名不能为空且不能超过 64 个字符。"
        if len(password_plain) < 6:
            return False, "密码长度至少为 6 位。"
        row = self.get_account_by_username(username)
        if row:
            return False, "该用户名已被注册。"
        pwd_hash = generate_password_hash(password_plain)
        try:
            self.execute(
                """
                INSERT INTO accounts (username, password_hash, role)
                VALUES (%s, %s, 'user')
                """,
                (username, pwd_hash),
            )
        except Error:
            return False, "注册失败，请稍后重试。"
        return True, "注册成功，请登录。"

    def authenticate(self, username: str, password_plain: str) -> dict[str, Any] | None:
        account = self.get_account_by_username(username)
        if not account:
            return None
        if check_password_hash(str(account["password_hash"]), password_plain):
            return {
                "account_id": int(account["account_id"]),
                "username": str(account["username"]),
                "role": str(account["role"]),
            }
        return None

    def movie_rating_stats(self, movie_id: int) -> dict[str, Any]:
        row = self.fetch_one(
            """
            SELECT AVG(score) AS avg_score, COUNT(*) AS rating_count
            FROM movie_ratings
            WHERE movie_id = %s
            """,
            (movie_id,),
        )
        if not row or row["rating_count"] == 0:
            return {"avg_score": None, "rating_count": 0}
        avg = float(row["avg_score"])
        return {"avg_score": round(avg, 1), "rating_count": int(row["rating_count"])}

    def get_user_rating(self, movie_id: int, account_id: int) -> dict[str, Any] | None:
        return self.fetch_one(
            """
            SELECT score
            FROM movie_ratings
            WHERE movie_id = %s AND account_id = %s
            """,
            (movie_id, account_id),
        )

    def upsert_movie_rating(self, movie_id: int, account_id: int, score: float) -> None:
        self.execute(
            """
            INSERT INTO movie_ratings (movie_id, account_id, score)
            VALUES (%s, %s, %s)
            ON DUPLICATE KEY UPDATE score = VALUES(score)
            """,
            (movie_id, account_id, score),
        )

    def list_movie_reviews_page(
        self, movie_id: int, page: int, page_size: int = 20
    ) -> tuple[list[dict[str, Any]], int]:
        safe_page = max(page, 1)
        safe_size = max(page_size, 1)
        offset = (safe_page - 1) * safe_size
        total_row = self.fetch_one(
            "SELECT COUNT(*) AS total FROM movie_reviews WHERE movie_id = %s",
            (movie_id,),
        )
        total = int(total_row["total"]) if total_row else 0
        rows = self.fetch_all(
            """
            SELECT r.content, r.created_at, a.username
            FROM movie_reviews AS r
            JOIN accounts AS a
              ON r.account_id = a.account_id
            WHERE r.movie_id = %s
            ORDER BY r.created_at DESC, r.review_id DESC
            LIMIT %s OFFSET %s
            """,
            (movie_id, safe_size, offset),
        )
        return rows, total

    def user_has_movie_review(self, movie_id: int, account_id: int) -> bool:
        row = self.fetch_one(
            """
            SELECT 1 AS ok
            FROM movie_reviews
            WHERE movie_id = %s AND account_id = %s
            """,
            (movie_id, account_id),
        )
        return bool(row)

    def insert_movie_review(self, movie_id: int, account_id: int, content: str) -> tuple[bool, str]:
        text = content.strip()
        if not text:
            return False, "评论内容不能为空。"
        if len(text) > 2000:
            return False, "评论内容过长。"
        if self.user_has_movie_review(movie_id, account_id):
            return False, "您已对该电影发表过评论。"
        try:
            self.execute(
                """
                INSERT INTO movie_reviews (movie_id, account_id, content)
                VALUES (%s, %s, %s)
                """,
                (movie_id, account_id, text),
            )
        except Error:
            return False, "发表评论失败。"
        return True, "评论已发布。"

    @staticmethod
    def format_error(error: Error) -> str:
        return f"{error.__class__.__name__}: {error}"

    @staticmethod
    def _clean_values(values: Iterable[str]) -> list[str]:
        seen: list[str] = []
        for value in values:
            normalized = str(value).strip()
            if normalized and normalized not in seen:
                seen.append(normalized)
        return seen

    @staticmethod
    def _make_external_code(source: str, raw_value: str, prefix: str) -> str:
        cleaned = re.sub(r"[^A-Za-z0-9]+", "", raw_value.upper())
        token = cleaned[:12] if cleaned else "AUTO"
        return f"{prefix}{source[:2]}{token}"[:20]

    def _ensure_company(self, cursor: Any, company_code: str, name: str, city: str) -> int:
        cursor.execute(
            """
            INSERT INTO production_companies (company_code, name, city)
            VALUES (%s, %s, %s)
            ON DUPLICATE KEY UPDATE company_id = LAST_INSERT_ID(company_id)
            """,
            (company_code, name, city),
        )
        company_id = cursor.lastrowid
        if company_id:
            return int(company_id)
        cursor.execute("SELECT company_id FROM production_companies WHERE company_code = %s", (company_code,))
        return int(cursor.fetchone()[0])

    def _ensure_genre(self, cursor: Any, genre_name: str) -> int:
        cursor.execute(
            """
            INSERT INTO genres (genre_name)
            VALUES (%s)
            ON DUPLICATE KEY UPDATE genre_id = LAST_INSERT_ID(genre_id)
            """,
            (genre_name,),
        )
        genre_id = cursor.lastrowid
        if genre_id:
            return int(genre_id)
        cursor.execute("SELECT genre_id FROM genres WHERE genre_name = %s", (genre_name,))
        return int(cursor.fetchone()[0])

    def _ensure_actor(self, cursor: Any, full_name: str, birth_date: str) -> int:
        cursor.execute(
            """
            INSERT INTO actors (full_name, birth_date)
            VALUES (%s, %s)
            ON DUPLICATE KEY UPDATE actor_id = LAST_INSERT_ID(actor_id)
            """,
            (full_name, birth_date or UNKNOWN_DATE),
        )
        actor_id = cursor.lastrowid
        if actor_id:
            return int(actor_id)
        cursor.execute(
            "SELECT actor_id FROM actors WHERE full_name = %s AND birth_date = %s",
            (full_name, birth_date or UNKNOWN_DATE),
        )
        return int(cursor.fetchone()[0])

    def _ensure_director(self, cursor: Any, full_name: str, birth_date: str) -> int:
        cursor.execute(
            """
            INSERT INTO directors (full_name, birth_date)
            VALUES (%s, %s)
            ON DUPLICATE KEY UPDATE director_id = LAST_INSERT_ID(director_id)
            """,
            (full_name, birth_date or UNKNOWN_DATE),
        )
        director_id = cursor.lastrowid
        if director_id:
            return int(director_id)
        cursor.execute(
            "SELECT director_id FROM directors WHERE full_name = %s AND birth_date = %s",
            (full_name, birth_date or UNKNOWN_DATE),
        )
        return int(cursor.fetchone()[0])
