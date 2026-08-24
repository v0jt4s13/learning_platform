from __future__ import annotations

import json as _json
import urllib.parse

from flask import Blueprint, flash, jsonify, redirect, render_template, request, url_for

from .service import ContentProjectService

content_editor_bp = Blueprint("content_editor", __name__, url_prefix="/editor")

_svc = ContentProjectService()

_DEFAULT_RULES: dict = {"cut_first_n_lines": 0, "cut_last_n_lines": 0, "title_from_line": 0, "bash_extra_prefixes": ""}


def _get_cookie_rules() -> dict | None:
    raw = request.cookies.get("ce_rules")
    if not raw:
        return None
    try:
        return _json.loads(urllib.parse.unquote(raw))
    except Exception:
        return None


@content_editor_bp.route("/", methods=["GET", "POST"])
def projects_list():
    if request.method == "POST":
        title = (request.form.get("title") or "").strip()
        if not title:
            flash("Podaj tytuł projektu.", "error")
            return redirect(url_for("content_editor.projects_list"))
        project = _svc.create_project(title)
        return redirect(url_for("content_editor.project_detail", slug=project["slug"]))
    projects = _svc.list_projects()
    return render_template("content_editor/projects_list.html", projects=projects)


@content_editor_bp.route("/mobile/", methods=["GET"])
def projects_mobile():
    # Feed view loads full project payloads because it renders trimmed content.
    projects = _svc.list_full_projects()
    return render_template("content_editor/projects_mobile.html", projects=projects, title="Projekty treści - projects_mobile")


@content_editor_bp.route("/<slug>/mobile/", methods=["GET"])
def project_mobile(slug: str):
    project = _svc.get_project(slug)
    if project is None:
        flash("Projekt nie istnieje.", "error")
        return redirect(url_for("content_editor.projects_list"))
    # Single-project feed reuses the mobile template with a one-item collection.
    project.setdefault("content_pieces", [])
    return render_template(
        "content_editor/projects_mobile.html",
        projects=[project],
        title=project.get("title") or "Projekt treści",
    )


@content_editor_bp.route("/<slug>/", methods=["GET"])
def project_detail(slug: str):
    project = _svc.get_project(slug)
    if project is None:
        flash("Projekt nie istnieje.", "error")
        return redirect(url_for("content_editor.projects_list"))
    project_rules = project.get("rules")
    cookie_rules  = _get_cookie_rules()
    if project_rules:
        rules        = project_rules
        rules_source = "project"
    elif cookie_rules:
        rules        = cookie_rules
        rules_source = "cookie"
    else:
        rules        = _DEFAULT_RULES.copy()
        rules_source = "default"
    return render_template("content_editor/project_detail.html",
                           project=project, rules=rules, rules_source=rules_source)


@content_editor_bp.route("/<slug>/rules", methods=["POST"])
def save_rules(slug: str):
    project = _svc.get_project(slug)
    if project is None:
        return jsonify({"ok": False, "error": "not found"}), 404
    try:
        rules = request.get_json(force=True)
    except Exception:
        return jsonify({"ok": False, "error": "bad json"}), 400
    _svc.save_project_rules(slug, rules)
    return jsonify({"ok": True})


@content_editor_bp.route("/<slug>/content/add", methods=["POST"])
def add_content(slug: str):
    project = _svc.get_project(slug)
    if project is None:
        flash("Projekt nie istnieje.", "error")
        return redirect(url_for("content_editor.projects_list"))

    raw_content = request.form.get("raw_content") or ""
    title = request.form.get("title") or ""

    try:
        trim_start = int(request.form.get("trim_start") or 0)
        trim_end = int(request.form.get("trim_end") or len(raw_content.replace("\r\n", "\n")))
    except ValueError:
        trim_start = 0
        trim_end = len(raw_content.replace("\r\n", "\n"))

    if not raw_content.strip():
        flash("Treść nie może być pusta.", "error")
        return redirect(url_for("content_editor.project_detail", slug=slug))

    _svc.add_content(slug, raw_content, trim_start, trim_end, title)
    flash("Treść została dodana.", "success")
    return redirect(url_for("content_editor.project_detail", slug=slug))


@content_editor_bp.route("/<slug>/content/<piece_id>/edit", methods=["GET", "POST"])
def edit_content(slug: str, piece_id: str):
    project = _svc.get_project(slug)
    if project is None:
        flash("Projekt nie istnieje.", "error")
        return redirect(url_for("content_editor.projects_list"))

    piece = _svc.get_content(slug, piece_id)
    if piece is None:
        flash("Treść nie istnieje.", "error")
        return redirect(url_for("content_editor.project_detail", slug=slug))

    if request.method == "POST":
        raw_content = request.form.get("raw_content") or ""
        title = request.form.get("title") or ""

        try:
            trim_start = int(request.form.get("trim_start") or 0)
            trim_end = int(request.form.get("trim_end") or len(raw_content.replace("\r\n", "\n")))
        except ValueError:
            trim_start = 0
            trim_end = len(raw_content.replace("\r\n", "\n"))

        if not raw_content.strip():
            flash("Treść nie może być pusta.", "error")
            return render_template("content_editor/content_edit.html", project=project, piece=piece)

        _svc.update_content(slug, piece_id, raw_content, trim_start, trim_end, title)
        flash("Treść została zaktualizowana.", "success")
        return redirect(url_for("content_editor.project_detail", slug=slug))

    return render_template("content_editor/content_edit.html", project=project, piece=piece)


@content_editor_bp.route("/<slug>/content/<piece_id>/delete", methods=["POST"])
def delete_content(slug: str, piece_id: str):
    _svc.delete_content(slug, piece_id)
    flash("Treść została usunięta.", "success")
    return redirect(url_for("content_editor.project_detail", slug=slug))
