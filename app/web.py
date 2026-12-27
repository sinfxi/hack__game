from __future__ import annotations

from pathlib import Path
from urllib.parse import quote_plus

from aiogram import Bot
from fastapi import FastAPI, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.config import get_web_base_url
from app.db import SessionLocal
from app.models import User
from app.restrictions import mute_chat_member
from app.security import read_panel_token
from app.services import (
    build_server,
    buy_item,
    collect_reactor,
    cool_server,
    dashboard_data,
    find_user_by_username,
    perform_attack,
    police_block,
    scan_target,
    select_server,
    upgrade_part,
    upgrade_reactor,
    upgrade_server,
    use_cooler,
)

BASE_DIR = Path(__file__).resolve().parent
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))

app = FastAPI(title="Cyber Arena Panel")
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")


def _q(s: str) -> str:
    return quote_plus(s.replace("\n", " ")[:180])


def _uid(token: str) -> int:
    uid = read_panel_token(token)
    if not uid:
        raise HTTPException(status_code=401, detail="Invalid/expired panel token. Get a new /panel link from bot.")
    return uid


def _bot() -> Bot | None:
    return getattr(app.state, "bot", None)


def _redirect(token: str, msg: str, scan: str = "") -> RedirectResponse:
    url = f"/p/{token}?msg={_q(msg)}"
    if scan:
        url += f"&scan={_q(scan)}"
    return RedirectResponse(url=url, status_code=303)


@app.get("/", response_class=HTMLResponse)
async def root():
    return HTMLResponse("<h3>Cyber Arena Panel</h3><p>از ربات تلگرام دستور /panel را بگیرید.</p>")


@app.get("/health")
async def health():
    return {"ok": True, "web_base_url": get_web_base_url()}


@app.get("/p/{token}", response_class=HTMLResponse)
async def panel(token: str, request: Request, msg: str = "", scan: str = ""):
    uid = _uid(token)
    async with SessionLocal() as session:
        data = await dashboard_data(session, uid)
        if not data:
            raise HTTPException(404, "User not found. Send /start to bot first.")
        await session.commit()
    return templates.TemplateResponse(
        "panel.html", {"request": request, "token": token, "d": data, "msg": msg, "scan_target": scan}
    )


@app.post("/p/{token}/scan", response_class=HTMLResponse)
async def panel_scan(token: str, request: Request, username: str = Form(...)):
    uid = _uid(token)
    async with SessionLocal() as session:
        target = await find_user_by_username(session, username)
        if not target:
            await session.commit()
            return _redirect(token, "⛔ هدف پیدا نشد (باید /start زده باشد).", username.lstrip("@"))
        text = await scan_target(session, target)
        data = await dashboard_data(session, uid)
        await session.commit()
    return templates.TemplateResponse(
        "panel.html", {"request": request, "token": token, "d": data, "msg": text, "scan_target": username.lstrip("@")}
    )


@app.post("/p/{token}/attack")
async def panel_attack(
    token: str,
    username: str = Form(...),
    method: str = Form("infil"),
    server_code: str = Form(""),
):
    uid = _uid(token)
    async with SessionLocal() as session:
        attacker = await session.get(User, uid)
        target = await find_user_by_username(session, username)
        if not attacker or not target:
            await session.commit()
            return _redirect(token, "⛔ هدف پیدا نشد.", username.lstrip("@"))
        res = await perform_attack(session, attacker, target, method, server_code=server_code or None)
        atk_group = attacker.last_group_id
        def_group = target.last_group_id
        await session.commit()

    if res.restricted:
        await mute_chat_member(_bot(), atk_group, uid)
    if res.defender_restricted:
        await mute_chat_member(_bot(), def_group, target.tg_id)
    return _redirect(token, res.message, username.lstrip("@"))


@app.post("/p/{token}/block")
async def panel_block(token: str, username: str = Form(...)):
    uid = _uid(token)
    async with SessionLocal() as session:
        officer = await session.get(User, uid)
        suspect = await find_user_by_username(session, username)
        if not officer or not suspect:
            await session.commit()
            return _redirect(token, "⛔ هدف پیدا نشد.", username.lstrip("@"))
        res = await police_block(session, officer, suspect)
        await session.commit()
    return _redirect(token, res.message, username.lstrip("@"))


@app.post("/p/{token}/upgrade")
async def panel_upgrade(token: str, part: str = Form(...)):
    uid = _uid(token)
    async with SessionLocal() as session:
        user = await session.get(User, uid)
        if not user:
            raise HTTPException(404)
        res = await upgrade_part(session, user, part)
        await session.commit()
    return _redirect(token, res.message)


@app.post("/p/{token}/cool")
async def panel_cool(token: str):
    uid = _uid(token)
    async with SessionLocal() as session:
        user = await session.get(User, uid)
        if not user:
            raise HTTPException(404)
        res = await use_cooler(session, user)
        await session.commit()
    return _redirect(token, res.message)


@app.post("/p/{token}/reactor/collect")
async def panel_reactor_collect(token: str):
    uid = _uid(token)
    async with SessionLocal() as session:
        user = await session.get(User, uid)
        if not user:
            raise HTTPException(404)
        res = await collect_reactor(session, user)
        await session.commit()
    return _redirect(token, res.message)


@app.post("/p/{token}/reactor/upgrade")
async def panel_reactor_upgrade(token: str):
    uid = _uid(token)
    async with SessionLocal() as session:
        user = await session.get(User, uid)
        if not user:
            raise HTTPException(404)
        res = await upgrade_reactor(session, user)
        await session.commit()
    return _redirect(token, res.message)


@app.post("/p/{token}/shop/buy")
async def panel_buy(token: str, code: str = Form(...)):
    uid = _uid(token)
    async with SessionLocal() as session:
        user = await session.get(User, uid)
        if not user:
            raise HTTPException(404)
        res = await buy_item(session, user, code)
        await session.commit()
    return _redirect(token, res.message)


@app.post("/p/{token}/server/build")
async def panel_server_build(token: str, code: str = Form(...)):
    uid = _uid(token)
    async with SessionLocal() as session:
        user = await session.get(User, uid)
        if not user:
            raise HTTPException(404)
        res = await build_server(session, user, code)
        await session.commit()
    return _redirect(token, res.message)


@app.post("/p/{token}/server/select")
async def panel_server_select(token: str, code: str = Form(...)):
    uid = _uid(token)
    async with SessionLocal() as session:
        user = await session.get(User, uid)
        if not user:
            raise HTTPException(404)
        res = await select_server(session, user, code)
        await session.commit()
    return _redirect(token, res.message)


@app.post("/p/{token}/server/upgrade")
async def panel_server_upgrade(token: str, code: str = Form("")):
    uid = _uid(token)
    async with SessionLocal() as session:
        user = await session.get(User, uid)
        if not user:
            raise HTTPException(404)
        res = await upgrade_server(session, user, code or None)
        await session.commit()
    return _redirect(token, res.message)


@app.post("/p/{token}/server/cool")
async def panel_server_cool(token: str, code: str = Form("")):
    uid = _uid(token)
    async with SessionLocal() as session:
        user = await session.get(User, uid)
        if not user:
            raise HTTPException(404)
        res = await cool_server(session, user, code or None)
        await session.commit()
    return _redirect(token, res.message)
