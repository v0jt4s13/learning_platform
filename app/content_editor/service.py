from __future__ import annotations

import json
import os
import re
import uuid
import datetime as dt
from pathlib import Path
from typing import Any


_PL_CHARS = str.maketrans(
    "ąćęłńóśźżĄĆĘŁŃÓŚŹŻ",
    "acelnoszzACELNOSZZ",
)

_DEFAULT_ROOT = Path(__file__).resolve().parent.parent.parent.parent / "data_files" / "content_projects"


def _projects_root() -> Path:
    env = os.getenv("CONTENT_PROJECTS_DIR")
    return Path(env) if env else _DEFAULT_ROOT


def slugify(title: str) -> str:
    slug = title.translate(_PL_CHARS).lower()
    slug = re.sub(r"[^a-z0-9]+", "-", slug)
    return slug.strip("-") or "projekt"


class ContentProjectService:

    def _root(self) -> Path:
        root = _projects_root()
        root.mkdir(parents=True, exist_ok=True)
        return root

    def _project_dir(self, slug: str) -> Path:
        return self._root() / slug

    def _project_file(self, slug: str) -> Path:
        return self._project_dir(slug) / "project.json"

    def _load(self, slug: str) -> dict | None:
        path = self._project_file(slug)
        if not path.exists():
            return None
        with open(path, encoding="utf-8") as f:
            return json.load(f)

    def _save(self, data: dict) -> None:
        slug = data["slug"]
        self._project_dir(slug).mkdir(parents=True, exist_ok=True)
        path = self._project_file(slug)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    # ------------------------------------------------------------------ projects

    def list_projects(self) -> list[dict]:
        root = self._root()
        projects = []
        for folder in sorted(root.iterdir()):
            if not folder.is_dir():
                continue
            pf = folder / "project.json"
            if not pf.exists():
                continue
            with open(pf, encoding="utf-8") as f:
                data = json.load(f)
            projects.append({
                "slug": data.get("slug", folder.name),
                "title": data.get("title", folder.name),
                "created_at": data.get("created_at"),
                "piece_count": len(data.get("content_pieces", [])),
            })
        projects.sort(key=lambda p: p.get("created_at") or "", reverse=True)
        return projects

    def list_full_projects(self) -> list[dict]:
        root = self._root()
        projects = []
        for folder in sorted(root.iterdir()):
            if not folder.is_dir():
                continue
            project = self._load(folder.name)
            if project is None:
                continue
            # Normalize missing content so feed views can render defensively.
            project.setdefault("content_pieces", [])
            projects.append(project)
        projects.sort(key=lambda p: p.get("created_at") or "", reverse=True)
        return projects

    def create_project(self, title: str) -> dict:
        slug = slugify(title)
        # make slug unique if collision
        base = slug
        counter = 1
        while self._project_file(slug).exists():
            slug = f"{base}-{counter}"
            counter += 1
        data: dict[str, Any] = {
            "title": title,
            "slug": slug,
            "created_at": dt.datetime.utcnow().isoformat(),
            "content_pieces": [],
        }
        self._save(data)
        return data

    def get_project(self, slug: str) -> dict | None:
        return self._load(slug)

    # ------------------------------------------------------------------ content pieces

    def add_content(
        self,
        slug: str,
        raw_content: str,
        trim_start: int,
        trim_end: int,
        title: str = "",
    ) -> dict | None:
        project = self._load(slug)
        if project is None:
            return None

        raw_content = raw_content.replace("\r\n", "\n")
        length = len(raw_content)
        trim_start = max(0, min(trim_start, length))
        trim_end = max(trim_start, min(trim_end, length))

        trimmed = raw_content[trim_start:trim_end]
        unused_before = raw_content[:trim_start]
        unused_after = raw_content[trim_end:]
        unused_raw = "\n---\n".join(p for p in [unused_before, unused_after] if p)

        piece: dict[str, Any] = {
            "id": str(uuid.uuid4()),
            "title": title.strip(),
            "raw_content": raw_content,
            "trimmed_content": trimmed,
            "unused_raw": unused_raw,
            "trim_start": trim_start,
            "trim_end": trim_end,
            "created_at": dt.datetime.utcnow().isoformat(),
            "updated_at": dt.datetime.utcnow().isoformat(),
        }
        project["content_pieces"].append(piece)
        self._save(project)
        return piece

    def get_content(self, slug: str, piece_id: str) -> dict | None:
        project = self._load(slug)
        if not project:
            return None
        for piece in project.get("content_pieces", []):
            if piece["id"] == piece_id:
                return piece
        return None

    def update_content(
        self,
        slug: str,
        piece_id: str,
        raw_content: str,
        trim_start: int,
        trim_end: int,
        title: str = "",
    ) -> dict | None:
        project = self._load(slug)
        if not project:
            return None

        raw_content = raw_content.replace("\r\n", "\n")
        length = len(raw_content)
        trim_start = max(0, min(trim_start, length))
        trim_end = max(trim_start, min(trim_end, length))

        trimmed = raw_content[trim_start:trim_end]
        unused_before = raw_content[:trim_start]
        unused_after = raw_content[trim_end:]
        unused_raw = "\n---\n".join(p for p in [unused_before, unused_after] if p)

        for piece in project.get("content_pieces", []):
            if piece["id"] == piece_id:
                piece["title"] = title.strip()
                piece["raw_content"] = raw_content
                piece["trimmed_content"] = trimmed
                piece["unused_raw"] = unused_raw
                piece["trim_start"] = trim_start
                piece["trim_end"] = trim_end
                piece["updated_at"] = dt.datetime.utcnow().isoformat()
                self._save(project)
                return piece
        return None

    def delete_content(self, slug: str, piece_id: str) -> bool:
        project = self._load(slug)
        if not project:
            return False
        before = len(project["content_pieces"])
        project["content_pieces"] = [
            p for p in project["content_pieces"] if p["id"] != piece_id
        ]
        if len(project["content_pieces"]) == before:
            return False
        self._save(project)
        return True

    def save_project_rules(self, slug: str, rules: dict) -> bool:
        project = self._load(slug)
        if project is None:
            return False
        project["rules"] = rules
        self._save(project)
        return True
