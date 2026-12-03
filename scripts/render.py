"""Gera a imagem 1080x1350 do post do dia a partir de uma entrada do calendario."""
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
W, H = 1080, 1350

THEMES = {
    "dark": dict(bg=(20, 17, 15), accent=(201, 169, 110), text=(238, 232, 220), muted=(140, 130, 115)),
    "light": dict(bg=(244, 239, 228), accent=(140, 104, 48), text=(34, 29, 24), muted=(120, 110, 95)),
}

HANDLE = "@365diasestoicos"

# Fonte do projeto primeiro (necessaria no GitHub Actions); Georgia so serve para teste local no Windows.
FONT_CANDIDATES = [
    ROOT / "fonts" / "serif.ttf",
    Path("C:/Windows/Fonts/georgia.ttf"),
]
FONT_ITALIC_CANDIDATES = [
    ROOT / "fonts" / "serif-italic.ttf",
    Path("C:/Windows/Fonts/georgiai.ttf"),
]


def load_font(candidates, size):
    for path in candidates:
        if path.exists():
            return ImageFont.truetype(str(path), size)
    raise FileNotFoundError(f"Nenhuma fonte encontrada em: {candidates}")


def wrap(draw, text, font, max_width):
    lines, current = [], ""
    for word in text.split():
        trial = f"{current} {word}".strip()
        if draw.textlength(trial, font=font) <= max_width:
            current = trial
        else:
            lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def centered(draw, y, text, font, fill):
    w = draw.textlength(text, font=font)
    draw.text(((W - w) / 2, y), text, font=font, fill=fill)


def spaced(draw, cy, text, font, fill, spacing):
    """Texto centralizado com espacamento entre letras (rotulos em caixa alta)."""
    widths = [draw.textlength(c, font=font) for c in text]
    x = (W - (sum(widths) + spacing * (len(text) - 1))) / 2
    for c, w in zip(text, widths):
        draw.text((x, cy), c, font=font, fill=fill)
        x += w + spacing


def fit_block(draw, text, cands, max_w, max_h, start, stop, spacing=1.3):
    for size in range(start, stop, -2):
        f = load_font(cands, size)
        lines = wrap(draw, text, f, max_w)
        if len(lines) * int(size * spacing) <= max_h:
            return f, lines, int(size * spacing)
    f = load_font(cands, stop)
    return f, wrap(draw, text, f, max_w), int(stop * spacing)


def render_with_apply(entry, out_path):
    """Card com a citacao original + autor e, abaixo, o complemento 'No trabalho' (aplicacao profissional)."""
    t = THEMES["dark" if entry["day"] % 2 else "light"]
    BG, GOLD, TEXT, MUTED = t["bg"], t["accent"], t["text"], t["muted"]
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    max_w = W - 2 * 110

    d.rectangle([40, 40, W - 40, H - 40], outline=GOLD, width=2)
    centered(d, 100, "365 DIAS ESTOICOS", load_font(FONT_CANDIDATES, 28), GOLD)
    d.line([(W / 2 - 40, 160), (W / 2 + 40, 160)], fill=GOLD, width=2)

    # 1) Citacao (com o texto no idioma original acima da traducao, quando houver)
    quote = f"“{entry['quote']}”"
    if entry.get("original"):
        of, olines, olh = fit_block(d, entry["original"], FONT_ITALIC_CANDIDATES, max_w, 170, 44, 28, spacing=1.3)
        y = 205 + (170 - len(olines) * olh) / 2
        for ln in olines:
            centered(d, y, ln, of, GOLD)
            y += olh
        qf, qlines, qlh = fit_block(d, quote, FONT_ITALIC_CANDIDATES, max_w, 240, 54, 32, spacing=1.32)
        top, bottom = 400, 640
    else:
        qf, qlines, qlh = fit_block(d, quote, FONT_ITALIC_CANDIDATES, max_w, 400, 66, 38, spacing=1.32)
        top, bottom = 215, 640
    y = top + ((bottom - top) - len(qlines) * qlh) / 2
    for ln in qlines:
        centered(d, y, ln, qf, TEXT)
        y += qlh
    label = entry["author"].upper() + (f" · {entry['ref'].upper()}" if entry.get("ref") else "")
    lf = load_font(FONT_CANDIDATES, 32)
    for size in range(32, 22, -2):
        lf = load_font(FONT_CANDIDATES, size)
        if d.textlength(label, font=lf) <= max_w:
            break
    centered(d, 668, label, lf, GOLD)

    # 2) Complemento de impacto
    d.line([(W / 2 - 60, 760), (W / 2 + 60, 760)], fill=GOLD, width=2)
    spaced(d, 790, "NO TRABALHO", load_font(FONT_CANDIDATES, 26), GOLD, 7)
    af, alines, alh = fit_block(d, entry["apply"], FONT_CANDIDATES, max_w - 20, 280, 50, 32, spacing=1.38)
    y = 850 + (300 - len(alines) * alh) / 2
    for ln in alines:
        centered(d, y, ln, af, TEXT)
        y += alh

    centered(d, H - 105, HANDLE, load_font(FONT_CANDIDATES, 26), MUTED)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, "JPEG", quality=95)
    return out_path


def render_cartao_trabalho(entry, out_path):
    """Cartao unico com a situacao de trabalho na frente: gancho, depois a citacao como apoio e, por fim, o 'No trabalho'."""
    t = THEMES["dark" if entry["day"] % 2 else "light"]
    BG, GOLD, TEXT, MUTED = t["bg"], t["accent"], t["text"], t["muted"]
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    max_w = W - 2 * 110

    d.rectangle([40, 40, W - 40, H - 40], outline=GOLD, width=2)
    centered(d, 100, "365 DIAS ESTOICOS", load_font(FONT_CANDIDATES, 28), GOLD)
    d.line([(W / 2 - 40, 160), (W / 2 + 40, 160)], fill=GOLD, width=2)

    # 1) Gancho: situacao de trabalho (chamada do perfil, nao e citacao)
    hf, hlines, hlh = fit_block(d, entry["hook"], FONT_CANDIDATES, max_w, 200, 76, 48, spacing=1.2)
    y = 215
    for ln in hlines:
        centered(d, y, ln, hf, TEXT)
        y += hlh
    if entry.get("hook2"):
        h2f, h2lines, h2lh = fit_block(d, entry["hook2"], FONT_ITALIC_CANDIDATES, max_w, 130, 62, 40, spacing=1.2)
        y += 10
        for ln in h2lines:
            centered(d, y, ln, h2f, GOLD)
            y += h2lh
    d.line([(W / 2 - 60, 570), (W / 2 + 60, 570)], fill=GOLD, width=2)

    # 2) A citacao como apoio
    qf, qlines, qlh = fit_block(d, f"\u201c{entry['quote']}\u201d", FONT_ITALIC_CANDIDATES, max_w, 240, 48, 30, spacing=1.3)
    y = 600 + (240 - len(qlines) * qlh) / 2
    for ln in qlines:
        centered(d, y, ln, qf, TEXT)
        y += qlh
    centered(d, 862, entry["author"].upper(), load_font(FONT_CANDIDATES, 30), GOLD)

    # 3) No trabalho
    d.line([(W / 2 - 60, 925), (W / 2 + 60, 925)], fill=GOLD, width=2)
    spaced(d, 955, "NO TRABALHO", load_font(FONT_CANDIDATES, 24), GOLD, 7)
    af, alines, alh = fit_block(d, entry["apply"], FONT_CANDIDATES, max_w - 20, 205, 38, 26, spacing=1.35)
    y = 995 + (205 - len(alines) * alh) / 2
    for ln in alines:
        centered(d, y, ln, af, TEXT)
        y += alh

    centered(d, H - 105, HANDLE, load_font(FONT_CANDIDATES, 26), MUTED)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, "JPEG", quality=95)
    return out_path


def render(entry, out_path):
    if entry.get("pergunta") and entry.get("hook") and entry.get("apply"):
        return render_cartao_trabalho(entry, out_path)
    if entry.get("apply"):
        return render_with_apply(entry, out_path)
    # dias impares: fundo escuro; pares: fundo claro (grade alternada, como os perfis grandes do nicho)
    t = THEMES["dark" if entry["day"] % 2 else "light"]
    BG, GOLD, TEXT, MUTED = t["bg"], t["accent"], t["text"], t["muted"]
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)

    margin = 110
    max_w = W - 2 * margin

    # Moldura fina
    d.rectangle([40, 40, W - 40, H - 40], outline=GOLD, width=2)

    # Cabecalho
    head = load_font(FONT_CANDIDATES, 30)
    centered(d, 120, "365 DIAS ESTOICOS", head, GOLD)
    d.line([(W / 2 - 40, 185), (W / 2 + 40, 185)], fill=GOLD, width=2)

    # Citacao: maior fonte que caiba na area util
    quote = f"\u201c{entry['quote']}\u201d"
    top, bottom = 270, 1050
    for size in range(76, 38, -2):
        qf = load_font(FONT_ITALIC_CANDIDATES, size)
        lines = wrap(d, quote, qf, max_w)
        line_h = int(size * 1.35)
        if len(lines) * line_h <= bottom - top:
            break
    block_h = len(lines) * line_h
    y = top + ((bottom - top) - block_h) / 2
    for line in lines:
        centered(d, y, line, qf, TEXT)
        y += line_h

    # Autor
    d.line([(W / 2 - 40, 1090), (W / 2 + 40, 1090)], fill=GOLD, width=2)
    af = load_font(FONT_CANDIDATES, 38)
    centered(d, 1120, entry["author"].upper(), af, GOLD)

    # Rodape
    hf = load_font(FONT_CANDIDATES, 26)
    centered(d, H - 110, HANDLE, hf, MUTED)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, "JPEG", quality=95)
    return out_path


SW, SH = 1080, 1920


def render_story_with_apply(entry, out_path):
    """Story 1080x1920 com a citacao original + autor e o complemento 'No trabalho'. Zona segura ~250px topo/base."""
    t = THEMES["dark" if entry["day"] % 2 else "light"]
    BG, GOLD, TEXT, MUTED = t["bg"], t["accent"], t["text"], t["muted"]
    img = Image.new("RGB", (SW, SH), BG)
    d = ImageDraw.Draw(img)
    max_w = SW - 2 * 100

    d.rectangle([40, 40, SW - 40, SH - 40], outline=GOLD, width=2)
    centered(d, 300, "365 DIAS ESTOICOS", load_font(FONT_CANDIDATES, 34), GOLD)
    d.line([(SW / 2 - 50, 365), (SW / 2 + 50, 365)], fill=GOLD, width=2)

    quote = f"“{entry['quote']}”"
    if entry.get("original"):
        of, olines, olh = fit_block(d, entry["original"], FONT_ITALIC_CANDIDATES, max_w, 200, 50, 30, spacing=1.3)
        y = 410 + (200 - len(olines) * olh) / 2
        for ln in olines:
            centered(d, y, ln, of, GOLD)
            y += olh
        qf, qlines, qlh = fit_block(d, quote, FONT_ITALIC_CANDIDATES, max_w, 340, 70, 36, spacing=1.32)
        top, bottom = 630, 960
    else:
        qf, qlines, qlh = fit_block(d, quote, FONT_ITALIC_CANDIDATES, max_w, 520, 82, 40, spacing=1.32)
        top, bottom = 420, 960
    y = top + ((bottom - top) - len(qlines) * qlh) / 2
    for ln in qlines:
        centered(d, y, ln, qf, TEXT)
        y += qlh
    label = entry["author"].upper() + (f" · {entry['ref'].upper()}" if entry.get("ref") else "")
    lf = load_font(FONT_CANDIDATES, 38)
    for size in range(38, 26, -2):
        lf = load_font(FONT_CANDIDATES, size)
        if d.textlength(label, font=lf) <= max_w:
            break
    centered(d, 985, label, lf, GOLD)

    d.line([(SW / 2 - 60, 1090), (SW / 2 + 60, 1090)], fill=GOLD, width=2)
    spaced(d, 1125, "NO TRABALHO", load_font(FONT_CANDIDATES, 30), GOLD, 8)
    af, alines, alh = fit_block(d, entry["apply"], FONT_CANDIDATES, max_w - 20, 330, 56, 34, spacing=1.38)
    y = 1190 + (340 - len(alines) * alh) / 2
    for ln in alines:
        centered(d, y, ln, af, TEXT)
        y += alh
    centered(d, 1640, HANDLE, load_font(FONT_CANDIDATES, 30), MUTED)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, "JPEG", quality=95)
    return out_path


def render_story(entry, out_path):
    if entry.get("apply"):
        return render_story_with_apply(entry, out_path)
    """Versao vertical 1080x1920 para Stories. Zona segura: o Instagram cobre ~250px no topo e na base."""
    t = THEMES["dark" if entry["day"] % 2 else "light"]
    BG, GOLD, TEXT, MUTED = t["bg"], t["accent"], t["text"], t["muted"]
    img = Image.new("RGB", (SW, SH), BG)
    d = ImageDraw.Draw(img)
    margin = 100
    max_w = SW - 2 * margin

    d.rectangle([40, 40, SW - 40, SH - 40], outline=GOLD, width=2)

    head = load_font(FONT_CANDIDATES, 36)
    centered(d, 330, "365 DIAS ESTOICOS", head, GOLD)
    d.line([(SW / 2 - 50, 400), (SW / 2 + 50, 400)], fill=GOLD, width=2)

    quote = f"“{entry['quote']}”"
    top, bottom = 470, 1330
    for size in range(96, 44, -2):
        qf = load_font(FONT_ITALIC_CANDIDATES, size)
        lines = wrap(d, quote, qf, max_w)
        line_h = int(size * 1.35)
        if len(lines) * line_h <= bottom - top:
            break
    y = top + ((bottom - top) - len(lines) * line_h) / 2
    for line in lines:
        centered(d, y, line, qf, TEXT)
        y += line_h

    d.line([(SW / 2 - 50, 1420), (SW / 2 + 50, 1420)], fill=GOLD, width=2)
    af = load_font(FONT_CANDIDATES, 46)
    centered(d, 1460, entry["author"].upper(), af, GOLD)
    hf = load_font(FONT_CANDIDATES, 32)
    centered(d, 1600, HANDLE, hf, MUTED)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, "JPEG", quality=95)
    return out_path


if __name__ == "__main__":
    day = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    entries = json.loads((ROOT / "data" / "calendar.json").read_text(encoding="utf-8"))
    entry = next(e for e in entries if e["day"] == day)
    print(render(entry, ROOT / "output" / f"dia-{day:03d}.jpg"))
