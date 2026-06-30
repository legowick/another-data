from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Any

import requests
from bs4 import BeautifulSoup


class ExternalMovieIngestionService:
    def __init__(self) -> None:
        project_root = Path(__file__).resolve().parents[1]
        file_env = self._load_ps1_env_file(project_root / "config.ps1")
        if not file_env:
            file_env = self._load_ps1_env_file(project_root / "config.example.ps1")
        self.omdb_api_key = self._env_value("OMDB_API_KEY", file_env)
        self.tmdb_api_key = self._env_value("TMDB_API_KEY", file_env)
        self.tmdb_bearer_token = self._env_value("TMDB_BEARER_TOKEN", file_env)
        self.session = requests.Session()
        self.session.headers.update(
            {
                "User-Agent": (
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/124.0.0.0 Safari/537.36"
                ),
                "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
                "Referer": "https://www.douban.com/",
            }
        )

    @staticmethod
    def _env_value(name: str, file_env: dict[str, str]) -> str:
        value = os.getenv(name, "").strip()
        if value:
            return value
        return file_env.get(name, "").strip()

    @staticmethod
    def _load_ps1_env_file(path: Path) -> dict[str, str]:
        if not path.exists():
            return {}

        env_map: dict[str, str] = {}
        pattern = re.compile(r'^\s*\$env:([A-Za-z_][A-Za-z0-9_]*)\s*=\s*"(.*)"\s*$')

        for raw_line in path.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#"):
                continue
            match = pattern.match(raw_line)
            if not match:
                continue
            key = match.group(1).strip()
            value = match.group(2)
            env_map[key] = value

        return env_map

    def available_sources(self) -> list[dict[str, str]]:
        return [
            {
                "id": "omdb",
                "name": "OMDb API",
                "status": "已配置" if self.omdb_api_key else "未配置 API Key",
            },
            {
                "id": "tmdb",
                "name": "TMDb API",
                "status": "已配置" if (self.tmdb_api_key or self.tmdb_bearer_token) else "未配置 API Key",
            },
            {
                "id": "douban",
                "name": "豆瓣网站爬虫",
                "status": "无需 API Key，直接抓取公开网页",
            },
        ]

    def search(self, source: str, query: str) -> list[dict[str, Any]]:
        source = source.lower().strip()
        if source == "omdb":
            return self._search_omdb(query)
        if source == "tmdb":
            return self._search_tmdb(query)
        if source == "douban":
            return self._search_douban(query)
        raise ValueError(f"Unsupported source: {source}")

    def fetch_detail(self, source: str, external_id: str) -> dict[str, Any]:
        source = source.lower().strip()
        if source == "omdb":
            return self._fetch_omdb_detail(external_id)
        if source == "tmdb":
            return self._fetch_tmdb_detail(external_id)
        if source == "douban":
            return self._fetch_douban_detail(external_id)
        raise ValueError(f"Unsupported source: {source}")

    def _search_douban(self, query: str) -> list[dict[str, Any]]:
        response = self.session.get(
            "https://m.douban.com/search/",
            params={"query": query, "type": "1002"},
            timeout=20,
        )
        response.raise_for_status()
        soup = BeautifulSoup(response.text, "html.parser")
        results: list[dict[str, Any]] = []
        seen_ids: set[str] = set()

        for link in soup.select("a[href*='/movie/subject/']"):
            href = link.get("href", "")
            subject_id = self._extract_douban_subject_id(href)
            if not subject_id or subject_id in seen_ids:
                continue

            title = self._extract_link_title(link)
            if not title:
                continue

            poster = ""
            image = link.find("img")
            if image:
                poster = image.get("src", "").strip()

            rating = self._extract_rating_near_link(link)
            summary = f"豆瓣条目{f' / 评分 {rating}' if rating else ''}"
            results.append(
                {
                    "source": "douban",
                    "external_id": subject_id,
                    "title": title,
                    "release_year": 2000,
                    "poster": poster,
                    "summary": summary,
                }
            )
            seen_ids.add(subject_id)

        return results

    def _search_omdb(self, query: str) -> list[dict[str, Any]]:
        if not self.omdb_api_key:
            raise RuntimeError("OMDb API Key 未配置，请在 config.ps1 中设置 OMDB_API_KEY。")
        try:
            response = self.session.get(
                "https://www.omdbapi.com/",
                params={"apikey": self.omdb_api_key, "s": query},
                timeout=20,
            )
            response.raise_for_status()
            payload = response.json()
        except requests.RequestException as exc:
            raise RuntimeError("OMDb 连接失败，请检查网络或 API Key 是否有效。") from exc
        if payload.get("Response") == "False":
            return []
        return [
            {
                "source": "omdb",
                "external_id": item.get("imdbID", ""),
                "title": item.get("Title", ""),
                "release_year": self._parse_year(item.get("Year")),
                "poster": item.get("Poster", ""),
                "summary": f"{item.get('Type', 'movie')} / {item.get('Year', '')}",
            }
            for item in payload.get("Search", [])
        ]

    def _fetch_omdb_detail(self, external_id: str) -> dict[str, Any]:
        if not self.omdb_api_key:
            raise RuntimeError("OMDb API Key 未配置，请在 config.ps1 中设置 OMDB_API_KEY。")
        try:
            response = self.session.get(
                "https://www.omdbapi.com/",
                params={"apikey": self.omdb_api_key, "i": external_id, "plot": "full"},
                timeout=20,
            )
            response.raise_for_status()
            payload = response.json()
        except requests.RequestException as exc:
            raise RuntimeError("OMDb 连接失败，请检查网络或 API Key 是否有效。") from exc
        if payload.get("Response") == "False":
            raise RuntimeError(payload.get("Error", "未找到影片详情。"))
        return {
            "source": "omdb",
            "external_id": payload.get("imdbID", external_id),
            "title": payload.get("Title", ""),
            "release_year": self._parse_year(payload.get("Year")),
            "duration_minutes": self._parse_runtime(payload.get("Runtime")),
            "synopsis": payload.get("Plot", ""),
            "company_name": payload.get("Production", "Unknown Studio"),
            "company_city": "Unknown",
            "genres": self._split_csv(payload.get("Genre", "")),
            "directors": self._split_csv(payload.get("Director", "")),
            "actors": self._split_csv(payload.get("Actors", "")),
            "poster": payload.get("Poster", ""),
            "raw": payload,
        }

    def _search_tmdb(self, query: str) -> list[dict[str, Any]]:
        headers = self._tmdb_headers()
        params = {"query": query, "language": "zh-CN"}
        if self.tmdb_api_key and not self.tmdb_bearer_token:
            params["api_key"] = self.tmdb_api_key
        try:
            response = self.session.get(
                "https://api.themoviedb.org/3/search/movie",
                params=params,
                headers=headers,
                timeout=20,
            )
            response.raise_for_status()
            payload = response.json()
        except requests.RequestException as exc:
            raise RuntimeError("TMDb 连接超时或被阻断，请检查网络、代理或接口权限。") from exc
        return [
            {
                "source": "tmdb",
                "external_id": str(item.get("id", "")),
                "title": item.get("title", ""),
                "release_year": self._parse_year(item.get("release_date", "")),
                "poster": self._tmdb_poster(item.get("poster_path")),
                "summary": item.get("overview", "")[:120],
            }
            for item in payload.get("results", [])
        ]

    def _fetch_tmdb_detail(self, external_id: str) -> dict[str, Any]:
        headers = self._tmdb_headers()
        params = {"append_to_response": "credits", "language": "zh-CN"}
        if self.tmdb_api_key and not self.tmdb_bearer_token:
            params["api_key"] = self.tmdb_api_key
        try:
            response = self.session.get(
                f"https://api.themoviedb.org/3/movie/{external_id}",
                params=params,
                headers=headers,
                timeout=20,
            )
            response.raise_for_status()
            payload = response.json()
        except requests.RequestException as exc:
            raise RuntimeError("TMDb ????????????????????????????????????") from exc
        credits = payload.get("credits", {})
        directors = []
        for item in credits.get("crew", []):
            if item.get("job") != "Director":
                continue
            person_detail = self._fetch_tmdb_person(item.get("id"))
            directors.append(
                {
                    "name": item.get("name", ""),
                    "birth_date": person_detail.get("birthday", ""),
                }
            )
        actors = []
        for item in credits.get("cast", [])[:12]:
            person_detail = self._fetch_tmdb_person(item.get("id"))
            actors.append(
                {
                    "name": item.get("name", ""),
                    "character": item.get("character", ""),
                    "birth_date": person_detail.get("birthday", ""),
                }
            )
        company = (payload.get("production_companies") or [{}])[0]
        return {
            "source": "tmdb",
            "external_id": str(payload.get("id", external_id)),
            "title": payload.get("title", ""),
            "release_year": self._parse_year(payload.get("release_date", "")),
            "duration_minutes": int(payload.get("runtime") or 90),
            "synopsis": payload.get("overview", ""),
            "company_name": company.get("name", "Unknown Studio"),
            "company_city": "Unknown",
            "genres": [genre.get("name", "") for genre in payload.get("genres", [])],
            "directors": directors,
            "actors": actors,
            "poster": self._tmdb_poster(payload.get("poster_path")),
            "raw": payload,
        }

    def _fetch_douban_detail(self, external_id: str) -> dict[str, Any]:
        url = f"https://m.douban.com/movie/subject/{external_id}/"
        try:
            response = self.session.get(url, timeout=20)
            response.raise_for_status()
        except requests.RequestException as exc:
            raise RuntimeError("豆瓣页面访问失败，请检查网络或目标站点是否可达。") from exc
        soup = BeautifulSoup(response.text, "html.parser")

        title = self._first_text(
            soup.select_one("meta[property='og:title']"),
            soup.select_one("meta[itemprop='name']"),
            soup.select_one("title"),
            fallback="未知电影",
        )
        title = title.replace(" - 电影", "").replace(" - 豆瓣", "").strip()
        year = self._parse_year(self._first_text(soup.select_one("#content h1 span.year"), fallback=""))
        runtime = self._parse_runtime(self._first_text(soup.select_one("span[property='v:runtime']"), fallback=""))
        synopsis = self._first_text(
            soup.select_one("span[property='v:summary']"),
            soup.select_one("meta[name='description']"),
            soup.select_one("meta[property='og:description']"),
            soup.select_one("span.all.hidden"),
            fallback="",
        )
        synopsis = self._extract_synopsis_from_description(synopsis)
        poster = ""
        poster_node = soup.select_one("meta[property='og:image'], meta[itemprop='image'], #mainpic img")
        if poster_node:
            poster = poster_node.get("content", "").strip() or poster_node.get("src", "").strip()

        info_text = self._first_text(soup.select_one("#info"), fallback="")
        if not info_text:
            info_text = self._first_text(
                soup.select_one("meta[name='keywords']"),
                soup.select_one("meta[name='description']"),
                fallback="",
            )
        company_name = self._extract_company_from_info(info_text)

        genres = [
            node.get_text(strip=True)
            for node in soup.select("span[property='v:genre']")
            if node.get_text(strip=True)
        ]
        if not genres:
            genres = self._extract_values_from_keywords(
                self._first_text(soup.select_one("meta[name='keywords']"), fallback="")
            )
        directors = [
            {"name": node.get_text(strip=True)}
            for node in soup.select("a[rel='v:directedBy']")
            if node.get_text(strip=True)
        ]
        actors = self._extract_cast(soup)
        rating = self._first_text(
            soup.select_one("meta[itemprop='ratingValue']"),
            soup.select_one("meta[name='ratingValue']"),
            fallback="",
        )

        return {
            "source": "douban",
            "external_id": external_id,
            "title": title,
            "release_year": year,
            "duration_minutes": runtime,
            "synopsis": synopsis,
            "company_name": company_name,
            "company_city": "Unknown",
            "genres": genres,
            "directors": directors,
            "actors": actors,
            "poster": poster,
            "raw": {"url": url, "info_text": info_text, "rating": rating},
        }

    def _fetch_tmdb_person(self, person_id: Any) -> dict[str, Any]:
        if person_id in (None, ''):
            return {}
        headers = self._tmdb_headers()
        params = {'language': 'zh-CN'}
        if self.tmdb_api_key and not self.tmdb_bearer_token:
            params['api_key'] = self.tmdb_api_key
        try:
            response = self.session.get(
                f'https://api.themoviedb.org/3/person/{person_id}',
                params=params,
                headers=headers,
                timeout=20,
            )
            response.raise_for_status()
            return response.json()
        except requests.RequestException:
            return {}

    def _tmdb_headers(self) -> dict[str, str]:
        if self.tmdb_bearer_token:
            return {"Authorization": f"Bearer {self.tmdb_bearer_token}"}
        if self.tmdb_api_key:
            return {}
        raise RuntimeError("TMDb API Key 未配置，请在 config.ps1 中设置 TMDB_API_KEY 或 TMDB_BEARER_TOKEN。")

    @staticmethod
    def _extract_douban_subject_id(url: str) -> str:
        match = re.search(r"/subject/(\d+)/", url)
        return match.group(1) if match else ""

    @staticmethod
    def _extract_link_title(link: Any) -> str:
        image = link.find("img")
        if image and image.get("alt"):
            return image.get("alt", "").strip()

        lines = [text.strip() for text in link.stripped_strings if text.strip()]
        for line in lines:
            if line != "搜索" and not re.fullmatch(r"\d+(\.\d+)?", line):
                return line
        return ""

    @staticmethod
    def _extract_rating_near_link(link: Any) -> str:
        parent_text = " ".join(text.strip() for text in link.parent.stripped_strings)
        match = re.search(r"\b(\d\.\d)\b", parent_text)
        return match.group(1) if match else ""

    @staticmethod
    def _first_text(*nodes: Any, fallback: str = "") -> str:
        for node in nodes:
            if node:
                text = ""
                if hasattr(node, "get"):
                    text = (node.get("content", "") or node.get("value", "")).strip()
                if not text and hasattr(node, "get_text"):
                    text = node.get_text(" ", strip=True)
                if text:
                    return text
        return fallback

    @staticmethod
    def _extract_company_from_info(info_text: str) -> str:
        patterns = [
            r"制片国家/地区:\s*([^\n/]+)",
            r"官方网站:\s*([^\n]+)",
            r"又名:\s*([^\n]+)",
        ]
        for pattern in patterns:
            match = re.search(pattern, info_text)
            if match:
                value = match.group(1).strip()
                if value:
                    return value[:100]
        return "豆瓣收录来源"

    @staticmethod
    def _extract_values_from_keywords(text: str) -> list[str]:
        values = [item.strip() for item in str(text).split(",") if item.strip()]
        blocked = {"豆瓣", "电影", "影讯", "预告片", "在线播放", "职员表"}
        return [value for value in values if value not in blocked][:4]

    @staticmethod
    def _extract_synopsis_from_description(text: str) -> str:
        description = str(text).strip()
        for marker in ("简介：", "简介:"):
            if marker in description:
                return description.split(marker, 1)[1].strip()
        return description

    @staticmethod
    def _extract_cast(soup: BeautifulSoup) -> list[dict[str, str]]:
        actors: list[dict[str, str]] = []
        seen_names: set[str] = set()

        for node in soup.select("#info .actor .attrs a, #info span.actor a, a[rel='v:starring']"):
            name = node.get_text(strip=True)
            if not name or name in seen_names:
                continue
            actors.append({"name": name, "character": ""})
            seen_names.add(name)

        return actors[:8]

    @staticmethod
    def _parse_year(value: str | None) -> int:
        text = str(value or "").strip()
        digits = "".join(ch for ch in text if ch.isdigit())
        if len(digits) >= 4:
            return int(digits[:4])
        return 2000

    @staticmethod
    def _parse_runtime(value: str | None) -> int:
        text = str(value or "").strip().lower().replace("min", "").strip()
        digits = "".join(ch for ch in text if ch.isdigit())
        return int(digits) if digits else 90

    @staticmethod
    def _split_csv(value: str) -> list[str]:
        return [item.strip() for item in str(value).split(",") if item.strip() and item.strip() != "N/A"]

    @staticmethod
    def _tmdb_poster(path: str | None) -> str:
        if not path:
            return ""
        return f"https://image.tmdb.org/t/p/w500{path}"
