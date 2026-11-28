#!/usr/bin/env python3
"""
Génère « Puzzles du Soir » — livre de puzzles original (20 pages).
Format intérieur Amazon KDP : 8,5 × 11 pouces (Letter), N&B.
Contenu 100 % original — prêt à publier (fichier intérieur).
"""

from __future__ import annotations

import random
from pathlib import Path

from reportlab.lib.colors import HexColor, white
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

FONT_DIR = Path("/usr/share/fonts/truetype/dejavu")
pdfmetrics.registerFont(TTFont("DejaVu", str(FONT_DIR / "DejaVuSans.ttf")))
pdfmetrics.registerFont(TTFont("DejaVuBold", str(FONT_DIR / "DejaVuSans-Bold.ttf")))
pdfmetrics.registerFont(TTFont("DejaVuSerif", str(FONT_DIR / "DejaVuSerif.ttf")))
pdfmetrics.registerFont(TTFont("DejaVuSerifBold", str(FONT_DIR / "DejaVuSerif-Bold.ttf")))
pdfmetrics.registerFont(TTFont("DejaVuMono", str(FONT_DIR / "DejaVuSansMono.ttf")))

PAGE_W, PAGE_H = letter
MARGIN = 0.7 * inch

INK = HexColor("#1a1a1a")
ACCENT = HexColor("#2c4a3e")
LIGHT = HexColor("#e8ebe6")
MID = HexColor("#8a9a8e")
LINE = HexColor("#333333")

OUT = Path(__file__).resolve().parent / "Puzzles_du_Soir_Interieur.pdf"


def footer(c: canvas.Canvas, page_num: int) -> None:
    c.setFont("DejaVu", 8)
    c.setFillColor(MID)
    c.drawCentredString(PAGE_W / 2, 0.4 * inch, f"— {page_num} —")
    c.setFont("DejaVu", 7)
    c.drawString(MARGIN, 0.4 * inch, "Puzzles du Soir")
    c.drawRightString(PAGE_W - MARGIN, 0.4 * inch, "Contenu original")


def header_band(c: canvas.Canvas, title: str, subtitle: str = "") -> float:
    y_top = PAGE_H - 0.55 * inch
    c.setFillColor(ACCENT)
    c.rect(0, y_top - 0.15 * inch, PAGE_W, 0.7 * inch, fill=1, stroke=0)
    c.setFillColor(white)
    c.setFont("DejaVuSerifBold", 16)
    c.drawCentredString(PAGE_W / 2, y_top + 0.18 * inch, title)
    if subtitle:
        c.setFont("DejaVu", 9)
        c.drawCentredString(PAGE_W / 2, y_top - 0.02 * inch, subtitle)
    return y_top - 0.45 * inch


def draw_wrapped(
    c: canvas.Canvas,
    text: str,
    x: float,
    y: float,
    max_width: float,
    font: str = "DejaVu",
    size: float = 10,
    leading: float = 14,
    color=INK,
) -> float:
    c.setFont(font, size)
    c.setFillColor(color)
    words = text.split()
    lines: list[str] = []
    current = ""
    for w in words:
        trial = f"{current} {w}".strip()
        if c.stringWidth(trial, font, size) <= max_width:
            current = trial
        else:
            if current:
                lines.append(current)
            current = w
    if current:
        lines.append(current)
    for line in lines:
        c.drawString(x, y, line)
        y -= leading
    return y


# --- Sudoku ---

def sudoku_complete(seed: int) -> list[list[int]]:
    r = random.Random(seed)
    base = 3
    side = base * base

    def pattern(r_, c_):
        return (base * (r_ % base) + r_ // base + c_) % side

    def shuffle(s):
        return r.sample(list(s), len(s))

    r_base = range(base)
    rows = [g * base + rr for g in shuffle(r_base) for rr in shuffle(r_base)]
    cols = [g * base + cc for g in shuffle(r_base) for cc in shuffle(r_base)]
    nums = shuffle(range(1, side + 1))
    return [[nums[pattern(r, c)] for c in cols] for r in rows]


def sudoku_puzzle(complete: list[list[int]], blanks: int, seed: int) -> list[list[int | None]]:
    r = random.Random(seed)
    board: list[list[int | None]] = [[v for v in row] for row in complete]
    cells = [(i, j) for i in range(9) for j in range(9)]
    r.shuffle(cells)
    for i, j in cells[:blanks]:
        board[i][j] = None
    return board


def draw_sudoku(c: canvas.Canvas, board: list[list[int | None]], x0: float, y0: float, size: float) -> None:
    cell = size / 9
    c.setStrokeColor(LINE)
    for i in range(10):
        c.setLineWidth(2.2 if i % 3 == 0 else 0.6)
        c.line(x0, y0 - i * cell, x0 + size, y0 - i * cell)
        c.line(x0 + i * cell, y0, x0 + i * cell, y0 - size)
    c.setFillColor(INK)
    c.setFont("DejaVuBold", 16)
    for i in range(9):
        for j in range(9):
            val = board[i][j]
            if val is not None:
                cx = x0 + j * cell + cell / 2
                cy = y0 - i * cell - cell / 2 - 5
                c.drawCentredString(cx, cy, str(val))


# --- Word search ---

def _normalize(word: str) -> str:
    table = str.maketrans(
        {
            "É": "E",
            "È": "E",
            "Ê": "E",
            "À": "A",
            "Â": "A",
            "Ô": "O",
            "Ù": "U",
            "Û": "U",
            "Î": "I",
            "Ï": "I",
            "Ç": "C",
            "-": "",
            " ": "",
        }
    )
    return word.upper().translate(table)


def make_word_search(words: list[str], size: int, seed: int) -> tuple[list[list[str]], list[str]]:
    r = random.Random(seed)
    grid = [["" for _ in range(size)] for _ in range(size)]
    placed: list[str] = []
    dirs = [(0, 1), (1, 0), (1, 1), (0, -1), (-1, 0), (1, -1), (-1, 1), (-1, -1)]

    for word in sorted(words, key=len, reverse=True):
        w = _normalize(word)
        for _ in range(250):
            dr, dc = r.choice(dirs)
            row = r.randint(0, size - 1)
            col = r.randint(0, size - 1)
            end_r = row + dr * (len(w) - 1)
            end_c = col + dc * (len(w) - 1)
            if not (0 <= end_r < size and 0 <= end_c < size):
                continue
            if any(grid[row + dr * k][col + dc * k] not in ("", ch) for k, ch in enumerate(w)):
                continue
            for k, ch in enumerate(w):
                grid[row + dr * k][col + dc * k] = ch
            placed.append(word.upper())
            break

    letters = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    for i in range(size):
        for j in range(size):
            if grid[i][j] == "":
                grid[i][j] = r.choice(letters)
    return grid, placed


def draw_word_search(c: canvas.Canvas, grid: list[list[str]], x0: float, y0: float, cell: float) -> None:
    n = len(grid)
    c.setFont("DejaVuMono", 11)
    c.setFillColor(INK)
    for i in range(n):
        for j in range(n):
            c.drawCentredString(x0 + j * cell + cell / 2, y0 - i * cell - 4, grid[i][j])


# --- Maze ---

def generate_maze(w: int, h: int, seed: int) -> list[list[int]]:
    r = random.Random(seed)
    H, W = 2 * h + 1, 2 * w + 1
    maze = [[1] * W for _ in range(H)]
    stack = [(0, 0)]
    visited = {(0, 0)}
    maze[1][1] = 0
    while stack:
        cy, cx = stack[-1]
        neighbors = []
        for dy, dx in ((0, 1), (1, 0), (0, -1), (-1, 0)):
            ny, nx = cy + dy, cx + dx
            if 0 <= ny < h and 0 <= nx < w and (ny, nx) not in visited:
                neighbors.append((ny, nx, dy, dx))
        if not neighbors:
            stack.pop()
            continue
        ny, nx, dy, dx = r.choice(neighbors)
        maze[2 * cy + 1 + dy][2 * cx + 1 + dx] = 0
        maze[2 * ny + 1][2 * nx + 1] = 0
        visited.add((ny, nx))
        stack.append((ny, nx))
    maze[1][0] = 0
    maze[H - 2][W - 1] = 0
    return maze


def draw_maze(c: canvas.Canvas, maze: list[list[int]], x0: float, y0: float, cell: float) -> None:
    H, W = len(maze), len(maze[0])
    c.setFillColor(INK)
    for i in range(H):
        for j in range(W):
            if maze[i][j] == 1:
                c.rect(x0 + j * cell, y0 - (i + 1) * cell, cell, cell, fill=1, stroke=0)
    c.setFillColor(ACCENT)
    c.setFont("DejaVuBold", 8)
    c.drawString(x0 - 32, y0 - cell * 1.5, "ENTRÉE")
    c.drawString(x0 + W * cell + 4, y0 - (H - 1.5) * cell, "SORTIE")


# --- Pages ---

def page_cover(c: canvas.Canvas) -> None:
    c.setFillColor(HexColor("#f4f6f2"))
    c.rect(0, 0, PAGE_W, PAGE_H, fill=1, stroke=0)
    c.setFillColor(ACCENT)
    c.rect(0, PAGE_H - 2.2 * inch, PAGE_W, 2.2 * inch, fill=1, stroke=0)
    c.rect(0, 0, PAGE_W, 1.1 * inch, fill=1, stroke=0)

    c.setFillColor(white)
    c.setFont("DejaVu", 11)
    c.drawCentredString(PAGE_W / 2, PAGE_H - 0.7 * inch, "COLLECTION DÉTENTE")
    c.setFont("DejaVuSerifBold", 36)
    c.drawCentredString(PAGE_W / 2, PAGE_H - 1.35 * inch, "Puzzles du Soir")
    c.setFont("DejaVu", 12)
    c.drawCentredString(PAGE_W / 2, PAGE_H - 1.85 * inch, "20 pages · Variété · Solutions incluses")

    c.setStrokeColor(ACCENT)
    c.setLineWidth(2)
    c.rect(MARGIN, 1.6 * inch, PAGE_W - 2 * MARGIN, PAGE_H - 4.2 * inch, fill=0, stroke=1)

    y = PAGE_H - 3.0 * inch
    items = [
        "Sudoku (facile → difficile)",
        "Mots mêlés thématiques",
        "Labyrinthes",
        "Mots croisés express",
        "Anagrammes & énigmes",
        "Suites logiques",
        "Cryptogramme",
        "Solutions complètes en fin d'ouvrage",
    ]
    c.setFillColor(INK)
    c.setFont("DejaVuSerifBold", 14)
    c.drawCentredString(PAGE_W / 2, y, "Au programme")
    y -= 0.45 * inch
    c.setFont("DejaVu", 12)
    for item in items:
        c.drawCentredString(PAGE_W / 2, y, f"*  {item}")
        y -= 0.32 * inch

    c.setFillColor(white)
    c.setFont("DejaVu", 10)
    c.drawCentredString(PAGE_W / 2, 0.55 * inch, "Idéal pour se détendre · Tous niveaux · Contenu original")
    c.showPage()


def page_intro(c: canvas.Canvas) -> None:
    y = header_band(c, "Bienvenue", "Comment utiliser ce livre")
    y -= 0.2 * inch
    paras = [
        "Ce livre regroupe des puzzles originaux conçus pour des sessions courtes : "
        "un café, un trajet, une pause du soir. Chaque page est indépendante : "
        "ouvrez où vous voulez.",
        "Matériel conseillé : crayon à papier et gomme. Pour les sudokus et mots "
        "croisés, notez les candidats au crayon avant d'encrer.",
        "Les solutions se trouvent aux pages 19 et 20. Essayez d'abord sans regarder — "
        "le plaisir est dans la découverte.",
        "Niveau : les premiers puzzles sont plus accessibles ; la difficulté augmente "
        "progressivement. Relevez le défi à votre rythme.",
    ]
    for p in paras:
        y = draw_wrapped(c, p, MARGIN, y, PAGE_W - 2 * MARGIN, size=11, leading=16)
        y -= 0.25 * inch

    y -= 0.15 * inch
    c.setFillColor(ACCENT)
    c.setFont("DejaVuSerifBold", 12)
    c.drawString(MARGIN, y, "Mentions légales (intérieur)")
    y -= 0.28 * inch
    legal = (
        "© 2026 — Puzzles du Soir. Tous droits réservés. Contenu original. "
        "Reproduction interdite sans autorisation. Publié indépendamment. "
        "Aucune affiliation avec Amazon, KDP ou des marques tierces. "
        "ISBN à renseigner lors de la publication. "
        "Auteur : à compléter avant mise en vente."
    )
    draw_wrapped(c, legal, MARGIN, y, PAGE_W - 2 * MARGIN, size=9, leading=13, color=MID)
    footer(c, 2)
    c.showPage()


def page_sudoku(
    c: canvas.Canvas,
    page: int,
    title: str,
    level: str,
    seed: int,
    blanks: int,
    solutions: dict,
) -> None:
    y = header_band(c, title, f"Niveau : {level} · Remplissez la grille 1–9")
    draw_wrapped(
        c,
        "Chaque ligne, colonne et carré 3×3 doit contenir les chiffres de 1 à 9, sans répétition.",
        MARGIN,
        y - 0.1 * inch,
        PAGE_W - 2 * MARGIN,
        size=10,
        leading=14,
    )
    complete = sudoku_complete(seed)
    puzzle = sudoku_puzzle(complete, blanks, seed + 7)
    solutions[f"sudoku_{page}"] = complete
    size = 5.2 * inch
    x0 = (PAGE_W - size) / 2
    y0 = PAGE_H - 2.6 * inch
    draw_sudoku(c, puzzle, x0, y0, size)
    footer(c, page)
    c.showPage()


def page_mots_meles(
    c: canvas.Canvas,
    page: int,
    theme: str,
    words: list[str],
    seed: int,
    solutions: dict,
) -> None:
    y = header_band(c, f"Mots mêlés — {theme}", "Trouvez tous les mots (toutes directions)")
    size = 12
    grid, placed = make_word_search(words, size, seed)
    solutions[f"mots_{page}"] = placed
    cell = 24
    grid_w = size * cell
    x0 = (PAGE_W - grid_w) / 2
    y0 = y - 0.1 * inch
    draw_word_search(c, grid, x0, y0, cell)

    list_y = y0 - size * cell - 0.35 * inch
    c.setFont("DejaVuSerifBold", 11)
    c.setFillColor(ACCENT)
    c.drawString(MARGIN, list_y, "Mots à trouver :")
    list_y -= 0.28 * inch
    c.setFont("DejaVu", 10)
    c.setFillColor(INK)
    col_w = (PAGE_W - 2 * MARGIN) / 3
    for idx, w in enumerate(placed):
        col = idx % 3
        row = idx // 3
        c.drawString(MARGIN + col * col_w, list_y - row * 0.26 * inch, f"• {w}")
    footer(c, page)
    c.showPage()


def page_labyrinthe(
    c: canvas.Canvas,
    page: int,
    title: str,
    wh: tuple[int, int],
    seed: int,
    cell: float,
) -> None:
    y = header_band(c, title, "Tracez le chemin de l'entrée à la sortie")
    w, h = wh
    maze = generate_maze(w, h, seed)
    maze_w = len(maze[0]) * cell
    maze_h = len(maze) * cell
    x0 = (PAGE_W - maze_w) / 2
    y0 = y - 0.3 * inch
    if y0 - maze_h < 1.0 * inch:
        scale = (y0 - 1.0 * inch) / maze_h
        cell *= scale
        maze_w = len(maze[0]) * cell
        x0 = (PAGE_W - maze_w) / 2
    draw_maze(c, maze, x0, y0, cell)
    footer(c, page)
    c.showPage()


def page_mots_croises(c: canvas.Canvas, page: int, solutions: dict) -> None:
    y = header_band(c, "Mots croisés express", "Remplissez la grille à l'aide des définitions")
    y -= 0.15 * inch

    # Grille 5×5 — mots : PLUME / RADIO / SALON ; PARCS / AIDES
    sol_letters = [
        list("PLUME"),
        list("A.I.A"),
        list("RADIO"),
        list("C.E.N"),
        list("SALON"),
    ]
    solutions["mots_croises"] = "H: PLUME, RADIO, SALON — V: PARCS, AIDES"

    cell = 40
    n = 5
    grid_size = n * cell
    x0 = (PAGE_W - grid_size) / 2
    y0 = y

    for i in range(n):
        for j in range(n):
            letter = sol_letters[i][j]
            x = x0 + j * cell
            yy = y0 - (i + 1) * cell
            if letter == ".":
                c.setFillColor(INK)
                c.rect(x, yy, cell, cell, fill=1, stroke=1)
            else:
                c.setFillColor(white)
                c.setStrokeColor(LINE)
                c.setLineWidth(1)
                c.rect(x, yy, cell, cell, fill=1, stroke=1)

    numbers = {(0, 0): "1", (0, 2): "2", (2, 0): "3", (4, 0): "5"}
    c.setFillColor(INK)
    c.setFont("DejaVu", 8)
    for (i, j), num in numbers.items():
        c.drawString(x0 + j * cell + 3, y0 - i * cell - 11, num)

    cy = y0 - grid_size - 0.4 * inch
    c.setFont("DejaVuSerifBold", 11)
    c.setFillColor(ACCENT)
    c.drawString(MARGIN, cy, "Horizontal")
    cy -= 0.28 * inch
    c.setFont("DejaVu", 10)
    c.setFillColor(INK)
    for clue in [
        "1. Instrument d'écriture à l'ancienne (5)",
        "3. Récepteur d'ondes hertziennes (5)",
        "5. Pièce de réception dans une maison (5)",
    ]:
        c.drawString(MARGIN + 10, cy, clue)
        cy -= 0.24 * inch

    cy -= 0.1 * inch
    c.setFont("DejaVuSerifBold", 11)
    c.setFillColor(ACCENT)
    c.drawString(MARGIN, cy, "Vertical")
    cy -= 0.28 * inch
    c.setFont("DejaVu", 10)
    c.setFillColor(INK)
    for clue in [
        "1. Jardins publics en ville (5)",
        "2. Secours, appuis (5)",
    ]:
        c.drawString(MARGIN + 10, cy, clue)
        cy -= 0.24 * inch

    footer(c, page)
    c.showPage()


def page_anagrammes(c: canvas.Canvas, page: int, solutions: dict) -> None:
    y = header_band(c, "Anagrammes", "Remettez les lettres dans le bon ordre")
    y -= 0.2 * inch
    items = [
        ("CHATEAU", "Un grand bâtiment fortifié"),
        ("LIBRAIRE", "Qui vend des livres"),
        ("HORLOGE", "Elle donne l'heure"),
        ("CUISINE", "Pièce où l'on prépare les repas"),
        ("VOYAGE", "Départ vers ailleurs"),
        ("JARDIN", "Espace planté près de la maison"),
        ("FENETRE", "Ouverture dans le mur"),
        ("MONTAGNE", "Relief élevé"),
        ("PARASOL", "Abri contre le soleil"),
        ("BICYCLETTE", "Deux roues et des pédales"),
    ]
    r = random.Random(42)
    puzzles = []
    for word, defn in items:
        letters = list(word)
        r.shuffle(letters)
        if "".join(letters) == word:
            letters = letters[::-1]
        puzzles.append(("".join(letters), defn, word))
    solutions["anagrammes"] = [w for _, _, w in puzzles]

    for i, (scr, defn, _) in enumerate(puzzles, 1):
        c.setFillColor(ACCENT)
        c.setFont("DejaVuBold", 12)
        c.drawString(MARGIN, y, f"{i}.  {scr}")
        c.setFillColor(MID)
        c.setFont("DejaVu", 9)
        c.drawString(MARGIN + 2.8 * inch, y, defn)
        c.setStrokeColor(MID)
        c.setLineWidth(0.5)
        c.line(MARGIN, y - 8, MARGIN + 2.5 * inch, y - 8)
        y -= 0.48 * inch

    footer(c, page)
    c.showPage()


def page_enigmes(c: canvas.Canvas, page: int, solutions: dict) -> None:
    y = header_band(c, "Énigmes & logique", "Réfléchissez… puis vérifiez en fin d'ouvrage")
    y -= 0.15 * inch
    enigmes = [
        (
            "Les trois interrupteurs",
            "Dans une pièce, trois interrupteurs. Un seul allume une ampoule "
            "dans une autre pièce (invisible). Vous pouvez manipuler les "
            "interrupteurs autant que vous voulez, mais vous ne pouvez "
            "entrer dans l'autre pièce qu'une seule fois. Comment savoir "
            "quel interrupteur commande l'ampoule ?",
        ),
        (
            "Le pont de nuit",
            "Quatre marcheurs doivent traverser un pont étroit de nuit. "
            "Il faut une lampe pour traverser. Au plus deux personnes en même "
            "temps, et la paire avance au rythme du plus lent. Temps : A=1 min, "
            "B=2 min, C=5 min, D=10 min. Comment tous passent-ils en 17 minutes ?",
        ),
        (
            "Suite numérique",
            "Complétez : 2 — 3 — 5 — 7 — 11 — 13 — ?",
        ),
        (
            "Suite des mois",
            "Quelle est la prochaine lettre ?  J F M A M J J A ?",
        ),
        (
            "Le plus lourd",
            "Qu'est-ce qui pèse plus lourd : un kilo de plumes ou un kilo de plomb ?",
        ),
    ]
    solutions["enigmes"] = [
        "Allumer le 1 longtemps puis l'éteindre ; allumer le 2 ; entrer : allumée=2, chaude éteinte=1, froide=3.",
        "A+B (2), A revient (1), C+D (10), B revient (2), A+B (2) = 17.",
        "17 (nombres premiers).",
        "S (septembre — initiales des mois).",
        "Aucun : un kilo = un kilo.",
    ]

    for title, body in enigmes:
        c.setFillColor(ACCENT)
        c.setFont("DejaVuSerifBold", 11)
        c.drawString(MARGIN, y, title)
        y -= 0.22 * inch
        y = draw_wrapped(c, body, MARGIN, y, PAGE_W - 2 * MARGIN, size=9.5, leading=13)
        y -= 0.18 * inch
        c.setStrokeColor(LIGHT)
        c.setLineWidth(1)
        c.line(MARGIN, y + 6, PAGE_W - MARGIN, y + 6)
        y -= 0.08 * inch

    footer(c, page)
    c.showPage()


def page_suites(c: canvas.Canvas, page: int, solutions: dict) -> None:
    y = header_band(c, "Suites logiques", "Trouvez le prochain élément de chaque suite")
    y -= 0.25 * inch
    suites = [
        ("1", "1  —  4  —  9  —  16  —  25  —  ?", "36 (carrés : 1², 2², 3²…)"),
        ("2", "3  —  6  —  12  —  24  —  48  —  ?", "96 (×2)"),
        ("3", "A  —  C  —  F  —  J  —  O  —  ?", "U (+2,+3,+4,+5,+6 lettres)"),
        ("4", "2  —  6  —  12  —  20  —  30  —  ?", "42 (n×(n+1))"),
        ("5", "Z  —  Y  —  X  —  W  —  V  —  ?", "U (alphabet inverse)"),
        ("6", "1  —  1  —  2  —  3  —  5  —  8  —  ?", "13 (Fibonacci)"),
        ("7", "10  —  19  —  37  —  73  —  ?", "145 (×2 −1)"),
        ("8", "Lundi  —  Mercredi  —  Vendredi  —  ?", "Dimanche (+2 jours)"),
    ]
    solutions["suites"] = [s[2] for s in suites]

    for num, prompt, _ in suites:
        c.setStrokeColor(ACCENT)
        c.setLineWidth(1.5)
        box_h = 0.7 * inch
        c.roundRect(MARGIN, y - box_h + 0.25 * inch, PAGE_W - 2 * MARGIN, box_h, 6, fill=0, stroke=1)
        c.setFillColor(ACCENT)
        c.setFont("DejaVuBold", 12)
        c.drawString(MARGIN + 12, y, f"Suite {num}")
        c.setFillColor(INK)
        c.setFont("DejaVu", 12)
        c.drawString(MARGIN + 90, y, prompt)
        c.setStrokeColor(MID)
        c.line(PAGE_W - MARGIN - 1.5 * inch, y - 4, PAGE_W - MARGIN - 20, y - 4)
        y -= 0.85 * inch

    footer(c, page)
    c.showPage()


def page_cryptogramme(c: canvas.Canvas, page: int, solutions: dict) -> None:
    y = header_band(c, "Cryptogramme", "Chaque lettre est remplacée par un symbole")
    y -= 0.1 * inch
    draw_wrapped(
        c,
        "Décryptez la citation. Même symbole = même lettre. Espaces conservés.",
        MARGIN,
        y,
        PAGE_W - 2 * MARGIN,
        size=10,
        leading=14,
    )
    y -= 0.35 * inch

    plain = "LA CURIOSITE EST LE COMMENCEMENT DE LA SAGESSE"
    alphabet = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    syms = list("@#$%&*+=?!~^<>()[]{}|;:/\\")
    mapping = {a: b for a, b in zip(alphabet, syms)}
    cipher = "".join(mapping.get(ch, ch) for ch in plain)
    solutions["crypto"] = plain

    c.setFont("DejaVuMono", 11)
    c.setFillColor(INK)
    max_w = PAGE_W - 2 * MARGIN
    line = ""
    for ch in cipher:
        trial = line + ch
        if c.stringWidth(trial, "DejaVuMono", 11) > max_w:
            c.drawString(MARGIN, y, line)
            y -= 22
            line = ch
        else:
            line = trial
    if line:
        c.drawString(MARGIN, y, line)
        y -= 36

    c.setFont("DejaVuSerifBold", 11)
    c.setFillColor(ACCENT)
    c.drawString(MARGIN, y, "Table de déchiffrement (notez au fur et à mesure)")
    y -= 0.35 * inch

    used = sorted({mapping[ch] for ch in plain if ch in mapping})
    for i, s in enumerate(used):
        x = MARGIN + (i % 10) * 52
        yy = y - (i // 10) * 40
        c.setStrokeColor(LINE)
        c.setLineWidth(0.8)
        c.rect(x, yy - 5, 40, 28, fill=0, stroke=1)
        c.setFont("DejaVuMono", 12)
        c.setFillColor(INK)
        c.drawCentredString(x + 12, yy + 8, s)
        c.drawString(x + 22, yy + 8, "=")

    y -= 100
    c.setFont("DejaVu", 10)
    c.setFillColor(MID)
    c.drawString(MARGIN, y, "Indice : le thème parle d'apprendre et de comprendre le monde.")
    footer(c, page)
    c.showPage()


def page_calculs(c: canvas.Canvas, page: int, solutions: dict) -> None:
    y = header_band(c, "Calculs croisés", "Placez les nombres pour que les opérations soient justes")
    y -= 0.2 * inch

    # Grille A
    c.setFillColor(ACCENT)
    c.setFont("DejaVuSerifBold", 13)
    c.drawString(MARGIN, y, "Grille A — Utilisez 1 à 9 une seule fois")
    y -= 0.3 * inch
    c.setFillColor(INK)
    c.setFont("DejaVuMono", 13)
    for line in ["□ + □ + □ = 6", "□ + □ + □ = 15", "□ + □ + □ = 24"]:
        c.drawString(MARGIN + 20, y, line)
        y -= 0.32 * inch
    y -= 0.2 * inch

    # Grille B
    c.setFillColor(ACCENT)
    c.setFont("DejaVuSerifBold", 13)
    c.drawString(MARGIN, y, "Grille B — Nombres : 3, 5, 7, 9, 15")
    y -= 0.3 * inch
    c.setFillColor(INK)
    c.setFont("DejaVuMono", 13)
    for line in ["□ + □ = 12", "□ × □ = 45", "Nombre restant = ?"]:
        c.drawString(MARGIN + 20, y, line)
        y -= 0.32 * inch
    y -= 0.25 * inch

    # Grille C
    c.setFillColor(ACCENT)
    c.setFont("DejaVuSerifBold", 13)
    c.drawString(MARGIN, y, "Grille C — Mini 2×2 (chiffres 1–4, une fois chacun)")
    y -= 0.28 * inch
    y = draw_wrapped(
        c,
        "Sommes : ligne 1 = 5, ligne 2 = 5, colonne 1 = 3, colonne 2 = 7.",
        MARGIN,
        y,
        PAGE_W - 2 * MARGIN,
        size=11,
        leading=15,
    )
    y -= 0.25 * inch
    cell = 44
    x0 = MARGIN + 40
    for i in range(2):
        for j in range(2):
            c.setStrokeColor(LINE)
            c.setFillColor(white)
            c.rect(x0 + j * cell, y - i * cell, cell, cell, fill=1, stroke=1)

    solutions["calculs"] = [
        "A: 1+2+3=6 ; 4+5+6=15 ; 7+8+9=24",
        "B: 7+5=12 ; 3×15=45 ; reste 9",
        "C: 1 4 / 2 3",
    ]
    footer(c, page)
    c.showPage()


def page_observation(c: canvas.Canvas, page: int, solutions: dict) -> None:
    y = header_band(c, "Observation & différences", "Trouvez l'intrus ou la différence")
    y -= 0.2 * inch
    items = [
        (
            "1. Intrus parmi les mots",
            "Pomme — Poire — Banane — Carotte — Cerise",
            "Carotte (légume ; les autres sont des fruits)",
        ),
        (
            "2. Intrus parmi les nombres",
            "16 — 25 — 36 — 48 — 49",
            "48 (pas un carré parfait)",
        ),
        (
            "3. Intrus parmi les métiers",
            "Boulanger — Pâtissier — Cuisinier — Menuisier — Traiteur",
            "Menuisier (bois ; les autres liés à l'alimentation)",
        ),
        (
            "4. Quelle série ne suit pas la règle ?",
            "■■□  |  ■□■  |  □■■  |  ■■■",
            "■■■ (les autres ont exactement deux noirs et un blanc)",
        ),
        (
            "5. Analogie",
            "Livre est à Lecture ce que Fourchette est à … ?",
            "Repas / Manger",
        ),
        (
            "6. Comptage",
            "Combien de triangles si l'on relie les milieux d'un grand triangle "
            "(4 petits triangles) ?",
            "5 (4 petits + 1 grand)",
        ),
    ]
    solutions["observation"] = [it[2] for it in items]

    for title, body, _ in items:
        c.setFillColor(ACCENT)
        c.setFont("DejaVuBold", 11)
        c.drawString(MARGIN, y, title)
        y -= 0.22 * inch
        y = draw_wrapped(c, body, MARGIN + 8, y, PAGE_W - 2 * MARGIN - 8, size=11, leading=15)
        c.setStrokeColor(MID)
        c.setLineWidth(0.6)
        c.line(MARGIN + 8, y - 2, MARGIN + 3 * inch, y - 2)
        c.setFont("DejaVu", 8)
        c.setFillColor(MID)
        c.drawString(MARGIN + 8, y - 14, "Votre réponse :")
        y -= 0.45 * inch

    footer(c, page)
    c.showPage()


def page_definitions(c: canvas.Canvas, page: int, solutions: dict) -> None:
    y = header_band(c, "Définitions express", "Trouvez le mot (cases = lettres)")
    y -= 0.2 * inch
    defs = [
        ("Partie du corps pour entendre", 7, "OREILLE"),
        ("Astre de la nuit", 4, "LUNE"),
        ("Liquide vital rouge", 4, "SANG"),
        ("Grand lieu public pour lire", 12, "BIBLIOTHEQUE"),
        ("Fruit rouge d'été", 5, "FRAISE"),
        ("Animal africain rayé", 5, "ZEBRE"),
        ("Capitale de la France", 5, "PARIS"),
        ("Inverse de chaud", 5, "FROID"),
        ("Mille mètres", 9, "KILOMETRE"),
        ("Oiseau symbole de paix", 8, "COLOMBE"),
        ("Boisson chaude du matin", 4, "CAFE"),
        ("Relief élevé, souvent enneigé", 8, "MONTAGNE"),
    ]
    solutions["definitions"] = [d[2] for d in defs]

    for i, (defn, n, _) in enumerate(defs, 1):
        c.setFillColor(INK)
        c.setFont("DejaVu", 10)
        c.drawString(MARGIN, y, f"{i}. {defn}")
        box = 14
        start_x = PAGE_W - MARGIN - n * (box + 2)
        for k in range(n):
            c.setStrokeColor(LINE)
            c.setLineWidth(0.7)
            c.rect(start_x + k * (box + 2), y - 3, box, box, fill=0, stroke=1)
        y -= 0.42 * inch

    footer(c, page)
    c.showPage()


def page_melange(c: canvas.Canvas, page: int, solutions: dict) -> None:
    y = header_band(c, "Page défi — mélange", "Trois mini-puzzles pour finir en beauté")
    y -= 0.1 * inch

    c.setFillColor(ACCENT)
    c.setFont("DejaVuSerifBold", 12)
    c.drawString(MARGIN, y, "A. Mini-sudoku 4×4 (chiffres 1–4)")
    y -= 0.1 * inch

    mini_complete = [
        [1, 2, 3, 4],
        [3, 4, 1, 2],
        [2, 1, 4, 3],
        [4, 3, 2, 1],
    ]
    mini_puzzle = [
        [1, None, None, 4],
        [None, 4, None, None],
        [None, None, 4, None],
        [4, None, None, 1],
    ]
    solutions["mini_sudoku"] = mini_complete
    cell = 32
    x0 = MARGIN + 20
    y0 = y
    for i in range(5):
        c.setLineWidth(2 if i % 2 == 0 else 0.6)
        c.setStrokeColor(LINE)
        c.line(x0, y0 - i * cell, x0 + 4 * cell, y0 - i * cell)
        c.line(x0 + i * cell, y0, x0 + i * cell, y0 - 4 * cell)
    c.setFont("DejaVuBold", 14)
    c.setFillColor(INK)
    for i in range(4):
        for j in range(4):
            v = mini_puzzle[i][j]
            if v:
                c.drawCentredString(x0 + j * cell + cell / 2, y0 - i * cell - cell / 2 - 4, str(v))

    c.setFillColor(ACCENT)
    c.setFont("DejaVuSerifBold", 12)
    c.drawString(MARGIN + 3.5 * inch, y + 0.1 * inch, "B. Énigme express")
    draw_wrapped(
        c,
        "Je suis plus léger qu'une plume, "
        "mais le plus fort ne peut me tenir "
        "longtemps. Que suis-je ?",
        MARGIN + 3.5 * inch,
        y - 0.15 * inch,
        3.2 * inch,
        size=10,
        leading=14,
    )
    solutions["enigme_express"] = "Le souffle / la respiration"

    y = y0 - 4 * cell - 0.5 * inch
    c.setFillColor(ACCENT)
    c.setFont("DejaVuSerifBold", 12)
    c.drawString(MARGIN, y, "C. Mot codé")
    y -= 0.28 * inch
    y = draw_wrapped(
        c,
        "Si A=1, B=2, … Z=26, quel mot forme la suite 19-15-12-5-9-12 ?",
        MARGIN,
        y,
        PAGE_W - 2 * MARGIN,
        size=11,
        leading=15,
    )
    solutions["mot_code"] = "SOLEIL"
    c.setStrokeColor(MID)
    c.line(MARGIN, y - 10, MARGIN + 3 * inch, y - 10)
    c.setFont("DejaVu", 8)
    c.setFillColor(MID)
    c.drawString(MARGIN, y - 22, "Réponse :")

    footer(c, page)
    c.showPage()


def page_solutions_1(c: canvas.Canvas, page: int, solutions: dict) -> None:
    y = header_band(c, "Solutions (1/2)", "Sudokus, mots mêlés, anagrammes…")
    y -= 0.1 * inch

    def section(title: str, y_: float) -> float:
        c.setFillColor(ACCENT)
        c.setFont("DejaVuSerifBold", 11)
        c.drawString(MARGIN, y_, title)
        return y_ - 0.2 * inch

    for key, label in [
        ("sudoku_3", "Sudoku Facile (p.3)"),
        ("sudoku_4", "Sudoku Moyen (p.4)"),
        ("sudoku_16", "Sudoku Défi (p.16)"),
    ]:
        if key not in solutions:
            continue
        y = section(label, y)
        c.setFont("DejaVuMono", 7)
        c.setFillColor(INK)
        for row in solutions[key]:
            c.drawString(MARGIN + 8, y, " ".join(str(v) for v in row))
            y -= 9
        y -= 8

    for key, label in [("mots_5", "Mots mêlés Voyage (p.5)"), ("mots_6", "Mots mêlés Cuisine (p.6)")]:
        if key not in solutions:
            continue
        y = section(label, y)
        y = draw_wrapped(
            c,
            ", ".join(solutions[key]),
            MARGIN + 8,
            y,
            PAGE_W - 2 * MARGIN - 8,
            size=8,
            leading=11,
        )
        y -= 10

    y = section("Mots croisés (p.9)", y)
    c.setFont("DejaVu", 8)
    c.setFillColor(INK)
    c.drawString(MARGIN + 8, y, solutions.get("mots_croises", ""))
    y -= 16

    y = section("Anagrammes (p.10)", y)
    y = draw_wrapped(
        c,
        ", ".join(solutions.get("anagrammes", [])),
        MARGIN + 8,
        y,
        PAGE_W - 2 * MARGIN - 8,
        size=8,
        leading=11,
    )
    footer(c, page)
    c.showPage()


def page_solutions_2(c: canvas.Canvas, page: int, solutions: dict) -> None:
    y = header_band(c, "Solutions (2/2)", "Énigmes, suites, cryptogramme…")
    y -= 0.1 * inch

    def block(title: str, lines: list[str], y_: float) -> float:
        c.setFillColor(ACCENT)
        c.setFont("DejaVuSerifBold", 10)
        c.drawString(MARGIN, y_, title)
        y_ -= 0.18 * inch
        for line in lines:
            y_ = draw_wrapped(
                c, line, MARGIN + 8, y_, PAGE_W - 2 * MARGIN - 8, size=8, leading=11
            )
            y_ -= 3
        return y_ - 8

    y = block(
        "Énigmes (p.11)",
        [f"{i+1}. {e}" for i, e in enumerate(solutions.get("enigmes", []))],
        y,
    )
    y = block(
        "Suites (p.12)",
        [f"{i+1}. {s}" for i, s in enumerate(solutions.get("suites", []))],
        y,
    )
    y = block("Cryptogramme (p.13)", [solutions.get("crypto", "")], y)
    y = block("Calculs (p.14)", solutions.get("calculs", []), y)
    y = block(
        "Observation (p.15)",
        [f"{i+1}. {s}" for i, s in enumerate(solutions.get("observation", []))],
        y,
    )
    y = block(
        "Définitions (p.17)",
        [f"{i+1}. {s}" for i, s in enumerate(solutions.get("definitions", []))],
        y,
    )
    mini = solutions.get("mini_sudoku", [])
    mini_txt = " / ".join("".join(str(x) for x in row) for row in mini) if mini else ""
    y = block(
        "Page défi (p.18)",
        [
            f"Mini-sudoku: {mini_txt}",
            f"Énigme: {solutions.get('enigme_express', '')}",
            f"Mot codé: {solutions.get('mot_code', '')}",
        ],
        y,
    )

    y -= 0.1 * inch
    c.setFillColor(ACCENT)
    c.setFont("DejaVuSerifBold", 11)
    c.drawCentredString(PAGE_W / 2, y, "Merci d'avoir joué — à bientôt pour de nouveaux puzzles !")
    footer(c, page)
    c.showPage()


def build() -> Path:
    solutions: dict = {}
    c = canvas.Canvas(str(OUT), pagesize=letter)
    c.setTitle("Puzzles du Soir — Livre de puzzles")
    c.setAuthor("Auteur indépendant")
    c.setSubject("Livre de puzzles original pour Amazon KDP")

    page_cover(c)  # 1
    page_intro(c)  # 2
    page_sudoku(c, 3, "Sudoku — Échauffement", "Facile", 101, 36, solutions)
    page_sudoku(c, 4, "Sudoku — Entrainement", "Moyen", 202, 44, solutions)
    page_mots_meles(
        c,
        5,
        "Voyage",
        ["AVION", "TRAIN", "HOTEL", "VALISE", "CARTE", "PLAGE", "BILLET", "GUIDE", "PASSPORT", "MONDE", "ROUTE", "GARE"],
        11,
        solutions,
    )
    page_mots_meles(
        c,
        6,
        "Cuisine",
        ["FARINE", "SUCRE", "FOUR", "RECETTE", "EPICE", "LEGUME", "FRUIT", "SAUCE", "COUTEAU", "ASSIETTE", "GATEAU", "SOUPE"],
        22,
        solutions,
    )
    page_labyrinthe(c, 7, "Labyrinthe — Promenade", (14, 18), 3, 16)
    page_labyrinthe(c, 8, "Labyrinthe — Forêt dense", (18, 22), 8, 13)
    page_mots_croises(c, 9, solutions)
    page_anagrammes(c, 10, solutions)
    page_enigmes(c, 11, solutions)
    page_suites(c, 12, solutions)
    page_cryptogramme(c, 13, solutions)
    page_calculs(c, 14, solutions)
    page_observation(c, 15, solutions)
    page_sudoku(c, 16, "Sudoku — Défi", "Difficile", 777, 52, solutions)
    page_definitions(c, 17, solutions)
    page_melange(c, 18, solutions)
    page_solutions_1(c, 19, solutions)
    page_solutions_2(c, 20, solutions)

    c.save()
    return OUT


if __name__ == "__main__":
    path = build()
    print(f"PDF généré : {path}")
