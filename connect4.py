"""
==============================================================
  CONNECT 4 USING MINIMAX
  Beginner-friendly Minimax Decision Visualizer
==============================================================
  HOW TO RUN:
    pip install pygame numpy
    python connect4_minimax.py

  CONTROLS:
    Mouse-move  → aim hover disc
    Left-click  → drop your piece
    R           → restart game
    Q / close   → quit
==============================================================
"""

import pygame
import numpy as np
import sys
import math
import time

# ──────────────────────────────────────────────────────────────
#  LAYOUT
# ──────────────────────────────────────────────────────────────
ROWS   = 6
COLS   = 7
SQ     = 86                        # pixels per grid cell
RADIUS = SQ // 2 - 6

BOARD_W  = COLS * SQ               # 602
HEADER_H = 70                      # title bar height
TRAY_H   = SQ                      # hover + score-bar row
GRID_H   = ROWS * SQ               # 516
STATUS_H = 38
BOARD_H  = HEADER_H + TRAY_H + GRID_H + STATUS_H   # total left side

PANEL_W  = 400                     # right panel
WIN_W    = BOARD_W + PANEL_W       # 1002
WIN_H    = BOARD_H                 # ~724

# Piece IDs
EMPTY = 0
HUMAN = 1
AI    = 2

AI_DEPTH = 4   # minimax search depth

# Animation: ms per column evaluation reveal
EVAL_DELAY_MS = 280

# ──────────────────────────────────────────────────────────────
#  PALETTE
# ──────────────────────────────────────────────────────────────
BG         = (11,  15,  22)
BG_BOARD   = (20,  28,  42)
BG_PANEL   = (15,  21,  34)
BORDER     = (32,  46,  68)
EMPTY_C    = (36,  48,  70)
HUMAN_C    = (235, 64,  90)        # red
AI_C       = (255, 200, 45)        # gold
WIN_C      = (255, 255, 255)
TEXT_C     = (195, 210, 235)
DIM_C      = (75,  98,  130)
GOOD_C     = (60,  210, 120)       # green  — positive score
BAD_C      = (220, 75,  95)        # red    — negative score
NEUTRAL_C  = (90,  120, 170)       # grey   — near-zero
BEST_C     = (255, 220, 50)        # yellow — best move
EVAL_C     = (120, 180, 255)       # blue   — currently evaluating
CARD_BG    = (22,  32,  52)
CARD_HL    = (30,  46,  76)        # highlighted card bg
SHADOW     = (8,   12,  20)

# ──────────────────────────────────────────────────────────────
#  BOARD LOGIC
# ──────────────────────────────────────────────────────────────

def create_board():
    return np.zeros((ROWS, COLS), dtype=int)

def drop_piece(board, row, col, piece):
    board[row][col] = piece

def is_valid_location(board, col):
    return board[ROWS - 1][col] == EMPTY

def get_next_open_row(board, col):
    for r in range(ROWS):
        if board[r][col] == EMPTY:
            return r
    return None

def get_valid_locations(board):
    return [c for c in range(COLS) if is_valid_location(board, c)]

def winning_move(board, piece):
    for r in range(ROWS):
        for c in range(COLS - 3):
            if all(board[r][c+i] == piece for i in range(4)): return True
    for r in range(ROWS - 3):
        for c in range(COLS):
            if all(board[r+i][c] == piece for i in range(4)): return True
    for r in range(ROWS - 3):
        for c in range(COLS - 3):
            if all(board[r+i][c+i] == piece for i in range(4)): return True
    for r in range(3, ROWS):
        for c in range(COLS - 3):
            if all(board[r-i][c+i] == piece for i in range(4)): return True
    return False

def get_winning_cells(board, piece):
    for r in range(ROWS):
        for c in range(COLS - 3):
            cells = [(r, c+i) for i in range(4)]
            if all(board[rc][cc] == piece for rc, cc in cells): return cells
    for r in range(ROWS - 3):
        for c in range(COLS):
            cells = [(r+i, c) for i in range(4)]
            if all(board[rc][cc] == piece for rc, cc in cells): return cells
    for r in range(ROWS - 3):
        for c in range(COLS - 3):
            cells = [(r+i, c+i) for i in range(4)]
            if all(board[rc][cc] == piece for rc, cc in cells): return cells
    for r in range(3, ROWS):
        for c in range(COLS - 3):
            cells = [(r-i, c+i) for i in range(4)]
            if all(board[rc][cc] == piece for rc, cc in cells): return cells
    return []

def is_terminal_node(board):
    return (winning_move(board, HUMAN) or winning_move(board, AI) or
            not get_valid_locations(board))

# ──────────────────────────────────────────────────────────────
#  HEURISTIC
# ──────────────────────────────────────────────────────────────

def score_window(window, piece):
    opp = HUMAN if piece == AI else AI
    s, pc, ec, oc = 0, window.count(piece), window.count(EMPTY), window.count(opp)
    if pc == 4:               s += 100
    elif pc == 3 and ec == 1: s += 5
    elif pc == 2 and ec == 2: s += 2
    if oc == 3 and ec == 1:   s -= 4
    return s

def score_board(board, piece):
    s = sum(int(board[r][COLS//2]) == piece for r in range(ROWS)) * 3
    for r in range(ROWS):
        row = [int(board[r][c]) for c in range(COLS)]
        for c in range(COLS - 3): s += score_window(row[c:c+4], piece)
    for c in range(COLS):
        col = [int(board[r][c]) for r in range(ROWS)]
        for r in range(ROWS - 3): s += score_window(col[r:r+4], piece)
    for r in range(ROWS - 3):
        for c in range(COLS - 3):
            s += score_window([board[r+i][c+i] for i in range(4)], piece)
    for r in range(3, ROWS):
        for c in range(COLS - 3):
            s += score_window([board[r-i][c+i] for i in range(4)], piece)
    return s

# ──────────────────────────────────────────────────────────────
#  MINIMAX  (Alpha-Beta Pruning)
#
#  KEY IDEA:
#    AI  = MAX player  → always picks the HIGHEST score
#    You = MIN player  → always picks the LOWEST  score
#
#  We look ahead AI_DEPTH moves into the future and assign a
#  score to each possible move. The AI picks the column with
#  the highest score.
# ──────────────────────────────────────────────────────────────

def minimax(board, depth, alpha, beta, maximizing):
    valid = get_valid_locations(board)
    term  = is_terminal_node(board)

    if term:
        if winning_move(board, AI):    return None,  100_000_000
        if winning_move(board, HUMAN): return None, -100_000_000
        return None, 0
    if depth == 0:
        return None, score_board(board, AI)

    best_col = valid[0]

    if maximizing:                         # AI's turn → maximize
        value = -math.inf
        for col in valid:
            row = get_next_open_row(board, col)
            tmp = board.copy()
            drop_piece(tmp, row, col, AI)
            _, sc = minimax(tmp, depth-1, alpha, beta, False)
            if sc > value:
                value, best_col = sc, col
            alpha = max(alpha, value)
            if alpha >= beta: break        # prune
        return best_col, value
    else:                                  # Human's turn → minimize
        value = math.inf
        for col in valid:
            row = get_next_open_row(board, col)
            tmp = board.copy()
            drop_piece(tmp, row, col, HUMAN)
            _, sc = minimax(tmp, depth-1, alpha, beta, True)
            if sc < value:
                value, best_col = sc, col
            beta = min(beta, value)
            if alpha >= beta: break        # prune
        return best_col, value


def compute_col_scores(board, is_ai=True):
    scores = {}
    piece = AI if is_ai else HUMAN
    next_is_maximizing = False if is_ai else True
    for col in get_valid_locations(board):
        row = get_next_open_row(board, col)
        tmp = board.copy()
        drop_piece(tmp, row, col, piece)
        _, sc = minimax(tmp, AI_DEPTH - 1, -math.inf, math.inf, next_is_maximizing)
        scores[col] = sc
    return scores

# ──────────────────────────────────────────────────────────────
#  SCORE LABEL HELPERS
# ──────────────────────────────────────────────────────────────

def score_label(s):
    """Human-readable score for the panel cards."""
    if s is None:        return "N/A"
    if s >=  10_000_000: return "WIN !"
    if s <= -10_000_000: return "LOSE!"
    if abs(s) >= 1000:   return f"{s/1000:+.1f}k"
    return f"{s:+d}"

def score_color(s, is_best=False):
    """Pick card accent colour based on score."""
    if is_best:          return BEST_C
    if s is None:        return DIM_C
    if s >=  10_000_000: return GOOD_C
    if s <= -10_000_000: return BAD_C
    if s > 2:            return GOOD_C
    if s < -2:           return BAD_C
    return NEUTRAL_C

# ──────────────────────────────────────────────────────────────
#  DRAW HELPERS
# ──────────────────────────────────────────────────────────────

def rounded_rect(surf, color, rect, r=8, border_color=None, border_w=0):
    pygame.draw.rect(surf, color, rect, border_radius=r)
    if border_color:
        pygame.draw.rect(surf, border_color, rect, width=border_w,
                         border_radius=r)

def draw_header(surf, fonts):
    """Big title bar at the very top of the board side."""
    fn_tiny, fn_small, fn_large, fn_title = fonts
    # Background strip
    pygame.draw.rect(surf, (16, 22, 36), (0, 0, BOARD_W, HEADER_H))
    pygame.draw.line(surf, BORDER, (0, HEADER_H), (BOARD_W, HEADER_H), 2)

    title = fn_title.render("CONNECT 4 USING MINIMAX", True, TEXT_C)
    surf.blit(title, (BOARD_W // 2 - title.get_width() // 2, 18))


def draw_scores_tray(surf, player_scores, fonts, hover_col,
                     col_scores, chosen_col, anim_offset, turn, game_over):
    """Tray row: score-bars + hover disc."""
    fn_tiny, fn_small, fn_large, fn_title = fonts
    tray_top = HEADER_H

    # Score bars
    if col_scores:
        bar_max_h = 34
        zero_y    = tray_top + SQ - 10

        for c in range(COLS):
            cx  = c * SQ + SQ // 2
            raw = col_scores.get(c)
            if raw is None:
                continue

            # clamp for display
            clamped = max(-200, min(200, raw if abs(raw) < 1_000_000 else (200 if raw>0 else -200)))
            bh      = max(int(abs(clamped) / 200 * bar_max_h), 3)
            bw      = SQ - 16
            is_best = (c == chosen_col)

            if clamped >= 0:
                clr  = BEST_C if is_best else GOOD_C
                rect = pygame.Rect(cx - bw//2, zero_y - bh, bw, bh)
            else:
                clr  = BAD_C
                rect = pygame.Rect(cx - bw//2, zero_y, bw, bh)

            if is_best:
                shadow = rect.inflate(8, 8)
                pygame.draw.rect(surf, BEST_C, shadow, border_radius=4)

            pygame.draw.rect(surf, clr, rect, border_radius=3)

            # Score label above bar
            lbl = fn_tiny.render(score_label(raw), True,
                                 BEST_C if is_best else TEXT_C)
            lx  = cx - lbl.get_width()//2
            ly  = (zero_y - bh - 14) if clamped >= 0 else (zero_y + bh + 2)
            surf.blit(lbl, (lx, ly))

        # zero line
        pygame.draw.line(surf, BORDER, (0, zero_y), (BOARD_W, zero_y), 1)

    # Hover disc
    if not game_over and hover_col is not None:
        clr = HUMAN_C if turn == HUMAN else AI_C
        x   = hover_col * SQ + SQ // 2
        y   = tray_top + SQ // 2 + int(4 * math.sin(anim_offset * 0.08))
        pygame.draw.circle(surf, clr, (x, y), RADIUS)

    # Chosen-column down-arrow
    if chosen_col is not None and not game_over:
        ax = chosen_col * SQ + SQ // 2
        ay = tray_top + SQ - 6
        pygame.draw.polygon(surf, BEST_C,
                            [(ax, ay), (ax-9, ay-14), (ax+9, ay-14)])


def draw_grid(surf, board, winning_cells, anim_offset):
    """Draw the 6×7 grid of circles."""
    grid_top = HEADER_H + TRAY_H
    br = pygame.Rect(0, grid_top, BOARD_W, GRID_H)
    pygame.draw.rect(surf, BG_BOARD, br, border_radius=12)
    pygame.draw.rect(surf, BORDER, br, width=2, border_radius=12)

    win_set = set(map(tuple, winning_cells))

    for r in range(ROWS):
        for c in range(COLS):
            cx  = c * SQ + SQ // 2
            cy  = (ROWS - r - 1) * SQ + SQ // 2 + grid_top
            val = board[r][c]

            if (r, c) in win_set:
                gr = int(RADIUS * 0.94 + 4 * math.sin(anim_offset * 0.15))
                pygame.draw.circle(surf, WIN_C, (cx, cy), gr + 4)
                pygame.draw.circle(surf,
                                   HUMAN_C if val == HUMAN else AI_C,
                                   (cx, cy), gr)
            else:
                pygame.draw.circle(surf, BORDER, (cx, cy), RADIUS + 4)
                if val == EMPTY:
                    pygame.draw.circle(surf, EMPTY_C, (cx, cy), RADIUS)
                elif val == HUMAN:
                    pygame.draw.circle(surf, HUMAN_C, (cx, cy), RADIUS)
                    pygame.draw.circle(surf, (255,120,140),
                                       (cx-RADIUS//4, cy-RADIUS//4), RADIUS//4)
                else:
                    pygame.draw.circle(surf, AI_C, (cx, cy), RADIUS)
                    pygame.draw.circle(surf, (255,230,120),
                                       (cx-RADIUS//4, cy-RADIUS//4), RADIUS//4)


def draw_status(surf, turn, game_over, winner, player_scores, fonts):
    fn_tiny, fn_small, fn_large, fn_title = fonts
    sy = HEADER_H + TRAY_H + GRID_H + 6

    # Score counters at edges
    surf.blit(fn_small.render(f"YOU: {player_scores[HUMAN]}", True, HUMAN_C),
              (10, sy + 4))
    ai_s = fn_small.render(f"AI: {player_scores[AI]}", True, AI_C)
    surf.blit(ai_s, (BOARD_W - ai_s.get_width() - 10, sy + 4))

    if game_over:
        if winner == HUMAN: msg, c = "YOU WIN!  (R = restart)", HUMAN_C
        elif winner == AI:  msg, c = "AI WINS!  (R = restart)", AI_C
        else:               msg, c = "DRAW!  (R = restart)",    TEXT_C
    elif turn == HUMAN:     msg, c = "YOUR TURN — click a column", HUMAN_C
    else:                   msg, c = "AI is thinking…",            AI_C

    t = fn_small.render(msg, True, c)
    surf.blit(t, (BOARD_W//2 - t.get_width()//2, sy + 4))


# ──────────────────────────────────────────────────────────────
#  RIGHT PANEL — Beginner-friendly Minimax visualizer
# ──────────────────────────────────────────────────────────────

def draw_panel(surf, fonts, col_scores, chosen_col,
               eval_step, turn_log, turn, game_over,
               hint_scores={}, hint_chosen_col=None, active_tab="AI"):
    fn_tiny, fn_small, fn_large, fn_title = fonts
    ox = BOARD_W
    pygame.draw.rect(surf, BG_PANEL, (ox, 0, PANEL_W, WIN_H))
    pygame.draw.line(surf, BORDER, (ox, 0), (ox, WIN_H), 2)

    pad = 14
    y = 10
    iw = PANEL_W - pad * 2

    title = fn_large.render("MINIMAX DECISIONS", True, TEXT_C)
    surf.blit(title, (ox + PANEL_W // 2 - title.get_width() // 2, y))
    y += title.get_height() + 6

    bw = (iw - 8) // 2
    for label, desc, clr in [("MAX = AI", "picks HIGHEST score", GOOD_C), ("MIN = YOU", "picks LOWEST score", BAD_C)]:
        bx = ox + pad if label.startswith("MAX") else ox + pad + bw + 8
        badge_rect = pygame.Rect(bx, y, bw, 38)
        rounded_rect(surf, (25, 38, 60), badge_rect, r=8, border_color=clr, border_w=2)
        surf.blit(fn_small.render(label, True, clr), (bx + bw // 2 - fn_small.size(label)[0] // 2, y + 3))
        surf.blit(fn_tiny.render(desc, True, DIM_C), (bx + bw // 2 - fn_tiny.size(desc)[0] // 2, y + 21))
    y += 46

    # Tabs
    tab_w = iw // 2
    tab_ai = pygame.Rect(ox + pad, y, tab_w, 36)
    tab_hint = pygame.Rect(ox + pad + tab_w, y, tab_w, 36)
    
    bg_ai = (30, 46, 76) if active_tab == "AI" else (18, 26, 42)
    rounded_rect(surf, bg_ai, tab_ai, r=8, border_color=(90, 120, 170) if active_tab == "AI" else BORDER, border_w=2 if active_tab=="AI" else 1)
    lbl_ai = fn_small.render("AI Move", True, TEXT_C if active_tab=="AI" else DIM_C)
    surf.blit(lbl_ai, (tab_ai.centerx - lbl_ai.get_width()//2, tab_ai.centery - lbl_ai.get_height()//2))

    bg_hint = (30, 46, 76) if active_tab == "HINT" else (18, 26, 42)
    rounded_rect(surf, bg_hint, tab_hint, r=8, border_color=(90, 120, 170) if active_tab == "HINT" else BORDER, border_w=2 if active_tab=="HINT" else 1)
    lbl_hint = fn_small.render("HINT", True, TEXT_C if active_tab=="HINT" else DIM_C)
    surf.blit(lbl_hint, (tab_hint.centerx - lbl_hint.get_width()//2, tab_hint.centery - lbl_hint.get_height()//2))
    
    y += 42
    pygame.draw.line(surf, BORDER, (ox + pad, y), (ox + PANEL_W - pad, y), 1)
    y += 8

    # ── 2. One-liner explanation ─────────────────────────────────
    explain = [
        "AI simulates every possible move,",
        "scores each one, then picks the BEST.",
    ]
    for line in explain:
        t = fn_tiny.render(line, True, DIM_C)
        surf.blit(t, (ox + PANEL_W//2 - t.get_width()//2, y))
        y += 15
    y += 6

    pygame.draw.line(surf, BORDER, (ox + pad, y), (ox + PANEL_W - pad, y), 1)
    y += 10

    # ── 3. Column evaluation cards ──────────────────────────────
    # eval_step: how many columns have been "revealed" so far (animation)
    # -1 means idle / human turn (show all if scores exist)

    show_scores = hint_scores if active_tab == "HINT" else col_scores
    show_best   = hint_chosen_col if active_tab == "HINT" else chosen_col
    is_active_eval = ((turn == AI and active_tab == "AI") or (turn == HUMAN and active_tab == "HINT"))

    heading_txt = "Evaluating moves…" if (is_active_eval and not game_over
                                          and eval_step >= 0
                                          and eval_step < COLS) else \
                  "Move Scores:"
    h = fn_small.render(heading_txt, True, TEXT_C)
    surf.blit(h, (ox + pad, y)); y += h.get_height() + 6

    card_h  = 42
    card_gap = 6
    valid_cols = [c for c in range(COLS) if show_scores.get(c) is not None] \
                 if show_scores else []

    # How many to show
    if eval_step < 0 or not show_scores:
        show_up_to = COLS   # show all (idle state)
    else:
        show_up_to = eval_step  # animated reveal

    for c in range(COLS):
        sc       = show_scores.get(c) if show_scores else None
        is_best  = (c == show_best and show_best is not None)
        is_curr  = (show_scores is not None and c == eval_step and is_active_eval)
        revealed = (show_scores is not None and c < show_up_to)

        cx     = ox + pad
        cy     = y
        crect  = pygame.Rect(cx, cy, iw, card_h)

        if is_curr and not game_over:
            # Pulse highlight — column being evaluated RIGHT NOW
            rounded_rect(surf, (30, 55, 95), crect, r=8,
                         border_color=EVAL_C, border_w=2)
            # Spinner dots
            for i in range(3):
                dx = cx + iw//2 - 18 + i * 18
                dy = cy + card_h//2
                alpha = int(180 + 75 * math.sin(time.time()*4 + i*1.2))
                r_dot = 5 if i == int(time.time()*3) % 3 else 4
                pygame.draw.circle(surf, EVAL_C, (dx, dy), r_dot)

            label_t = fn_small.render(f"Column {c}", True, EVAL_C)
            eval_t  = fn_tiny.render("Evaluating…", True, DIM_C)
            surf.blit(label_t, (cx + 10, cy + 6))
            surf.blit(eval_t,  (cx + 10, cy + 24))

        elif revealed and sc is not None:
            # Revealed card
            clr = score_color(sc, is_best)
            bg  = CARD_HL if is_best else CARD_BG
            rounded_rect(surf, bg, crect, r=8,
                         border_color=clr, border_w=2 if is_best else 1)

            # Column label
            col_lbl = fn_small.render(f"Column {c}", True,
                                      BEST_C if is_best else TEXT_C)
            surf.blit(col_lbl, (cx + 10, cy + 6))

            # Arrow  →
            arr = fn_small.render("→", True, DIM_C)
            surf.blit(arr, (cx + 95, cy + 6))

            # Score pill
            sc_txt = score_label(sc)
            pill_w = max(fn_large.size(sc_txt)[0] + 18, 70)
            pill_r = pygame.Rect(cx + iw - pill_w - 6, cy + 6,
                                 pill_w, card_h - 14)
            rounded_rect(surf, clr, pill_r, r=6)
            sc_lbl = fn_large.render(sc_txt, True, BG)
            surf.blit(sc_lbl,
                      (pill_r.centerx - sc_lbl.get_width()//2,
                       pill_r.centery - sc_lbl.get_height()//2))

            # Best move star badge
            if is_best:
                star = fn_small.render("★ BEST", True, BEST_C)
                surf.blit(star, (cx + 115, cy + 6))

            # Subtle "good/bad" sub-label
            if abs(sc) < 10_000_000:
                if sc > 2:   qual = "good move"
                elif sc < -2: qual = "risky"
                else:         qual = "neutral"
                ql = fn_tiny.render(qual, True, clr)
                surf.blit(ql, (cx + 10, cy + 24))

        else:
            # Not yet revealed
            rounded_rect(surf, (18, 26, 42), crect, r=8,
                         border_color=BORDER, border_w=1)
            ph = fn_small.render(f"Column {c}", True, (45, 60, 90))
            surf.blit(ph, (cx + 10, cy + 12))
            dots = fn_tiny.render("· · ·", True, (40, 55, 80))
            surf.blit(dots, (cx + iw - dots.get_width() - 12, cy + 14))

        y += card_h + card_gap

    y += 4

    # ── 4. Best-move banner ──────────────────────────────────────
    if show_best is not None and show_scores:
        pygame.draw.line(surf, BORDER,
                         (ox+pad, y), (ox+PANEL_W-pad, y), 1)
        y += 8
        banner = pygame.Rect(ox + pad, y, iw, 46)
        rounded_rect(surf, (40, 55, 20), banner, r=10,
                     border_color=BEST_C, border_w=2)
        bsc = show_scores.get(show_best)
        line1 = fn_large.render(f"✅  Best Move:  Column {show_best}", True, BEST_C)
        lbl_msg = "AI picks the HIGHEST score  (MAX)" if active_tab == "AI" else "You should pick the LOWEST score (MIN)"
        line2 = fn_tiny.render(
            f"Score: {score_label(bsc)}   |   {lbl_msg}",
            True, DIM_C)
        surf.blit(line1, (ox + PANEL_W//2 - line1.get_width()//2, y + 4))
        surf.blit(line2, (ox + PANEL_W//2 - line2.get_width()//2, y + 28))
        y += 54

    elif turn == HUMAN and not game_over and active_tab == "AI":
        pygame.draw.line(surf, BORDER,
                         (ox+pad, y), (ox+PANEL_W-pad, y), 1)
        y += 8
        wait = pygame.Rect(ox + pad, y, iw, 40)
        rounded_rect(surf, (24, 34, 52), wait, r=10,
                     border_color=HUMAN_C, border_w=1)
        wt = fn_small.render("Waiting for your move…", True, HUMAN_C)
        surf.blit(wt, (ox + PANEL_W//2 - wt.get_width()//2, y + 10))
        y += 48
    elif turn == HUMAN and not game_over and active_tab == "HINT" and not hint_scores:
        pygame.draw.line(surf, BORDER,
                         (ox+pad, y), (ox+PANEL_W-pad, y), 1)
        y += 8
        btn = pygame.Rect(ox + pad, y, iw, 40)
        rounded_rect(surf, (30, 46, 76), btn, r=10, border_color=(90, 120, 170), border_w=2)
        wt = fn_small.render("Click here to compute Hint", True, TEXT_C)
        surf.blit(wt, (ox + PANEL_W//2 - wt.get_width()//2, y + 10))
        y += 48

    # ── 5. Turn history log ──────────────────────────────────────
    if turn_log:
        pygame.draw.line(surf, BORDER,
                         (ox+pad, y), (ox+PANEL_W-pad, y), 1)
        y += 8
        hdr = fn_tiny.render("TURN LOG", True, DIM_C)
        surf.blit(hdr, (ox + pad, y)); y += hdr.get_height() + 4

        for entry in turn_log[-6:]:
            lt = fn_tiny.render(entry["text"], True, entry["color"])
            surf.blit(lt, (ox + pad, y)); y += 15


# ──────────────────────────────────────────────────────────────
#  FULL FRAME RENDER
# ──────────────────────────────────────────────────────────────

def draw_all(surf, board, fonts, hover_col, game_over, winner,
             winning_cells, turn, player_scores, anim_offset,
             col_scores, chosen_col, eval_step, turn_log,
             hint_scores={}, hint_chosen_col=None, active_tab="AI"):

    surf.fill(BG)

    draw_header(surf, fonts)
    show_scores = hint_scores if active_tab == "HINT" else col_scores
    show_best   = hint_chosen_col if active_tab == "HINT" else chosen_col

    draw_scores_tray(surf, player_scores, fonts, hover_col,
                     show_scores, show_best, anim_offset, turn, game_over)
    draw_grid(surf, board, winning_cells, anim_offset)
    draw_status(surf, turn, game_over, winner, player_scores, fonts)
    draw_panel(surf, fonts, col_scores, chosen_col,
               eval_step, turn_log, turn, game_over,
               hint_scores, hint_chosen_col, active_tab)

    pygame.display.flip()


# ──────────────────────────────────────────────────────────────
#  ANIMATED EVALUATION SEQUENCE
#  Reveals column cards one by one before making the final move.
# ──────────────────────────────────────────────────────────────

def animate_evaluation(surf, board, fonts, hover_col, game_over, winner,
                        winning_cells, player_scores, anim_offset,
                        col_scores, chosen_col, turn_log,
                        turn=AI, active_tab="AI"):
    """
    Animate the minimax decision process:
      - Show "Evaluating column N…" for each column
      - Then reveal its score
      - Finally highlight the best column
    """
    valid = get_valid_locations(board)

    # Step through each column
    for step in range(COLS + 1):   # +1 for "all done" frame
        t_start = pygame.time.get_ticks()

        while pygame.time.get_ticks() - t_start < EVAL_DELAY_MS:
            for ev in pygame.event.get():
                if ev.type == pygame.QUIT:
                    pygame.quit(); sys.exit()
                if ev.type == pygame.KEYDOWN and ev.key == pygame.K_q:
                    pygame.quit(); sys.exit()

            if active_tab == "AI":
                draw_all(surf, board, fonts, hover_col, False, None, [],
                         turn, player_scores, anim_offset,
                         col_scores, chosen_col if step >= COLS else None,
                         step, turn_log, {}, None, active_tab)
            else:
                draw_all(surf, board, fonts, hover_col, False, None, [],
                         turn, player_scores, anim_offset,
                         {}, None,
                         step, turn_log, col_scores, chosen_col if step >= COLS else None, active_tab)

            pygame.time.wait(16)


# ──────────────────────────────────────────────────────────────
#  MAIN
# ──────────────────────────────────────────────────────────────

def main():
    pygame.init()
    surf = pygame.display.set_mode((WIN_W, WIN_H))
    pygame.display.set_caption("Connect 4 Using Minimax")

    # Font sizes: tiny, small, large, title
    fn_tiny  = pygame.font.SysFont("monospace", 13, bold=True)
    fn_small = pygame.font.SysFont("monospace", 16, bold=True)
    fn_large = pygame.font.SysFont("monospace", 20, bold=True)
    fn_title = pygame.font.SysFont("monospace", 26, bold=True)
    fonts    = (fn_tiny, fn_small, fn_large, fn_title)

    def reset(keep_scores=None):
        s = keep_scores if keep_scores else {HUMAN: 0, AI: 0}
        return dict(
            board         = create_board(),
            game_over     = False,
            turn          = HUMAN,
            winner        = None,
            winning_cells = [],
            hover_col     = None,
            anim_offset   = 0,
            player_scores = s,
            col_scores    = {},
            chosen_col    = None,
            hint_scores   = {},
            hint_chosen_col = None,
            active_tab    = "AI",
            eval_step     = -1,
            turn_log      = [],
        )

    state = reset()
    clock = pygame.time.Clock()

    while True:
        state["anim_offset"] += 1
        clock.tick(60)

        # ── Events ──────────────────────────────────────────────
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                pygame.quit(); sys.exit()

            if ev.type == pygame.KEYDOWN:
                if ev.key == pygame.K_q:
                    pygame.quit(); sys.exit()
                if ev.key == pygame.K_r:
                    state = reset(state["player_scores"])

            if ev.type == pygame.MOUSEMOTION and not state["game_over"]:
                mx = ev.pos[0]
                if mx < BOARD_W:
                    state["hover_col"] = min(mx // SQ, COLS - 1)
                else:
                    state["hover_col"] = None

            if ev.type == pygame.MOUSEBUTTONDOWN and not state["game_over"]:
                mx, my = ev.pos
                if mx >= BOARD_W:
                    ox = BOARD_W
                    pad = 14
                    iw = PANEL_W - pad * 2
                    tab_w = iw // 2
                    title_h = fonts[2].get_height() + 6
                    badge_h = 38 + 24
                    tab_y = 10 + title_h + badge_h + 8 - 14 # roughly
                    tab_ai = pygame.Rect(ox + pad, 10 + title_h + 46, tab_w, 36)
                    tab_hint = pygame.Rect(ox + pad + tab_w, 10 + title_h + 46, tab_w, 36)
                    
                    if tab_ai.collidepoint(mx, my):
                        state["active_tab"] = "AI"
                    elif tab_hint.collidepoint(mx, my):
                        state["active_tab"] = "HINT"
                        if state["turn"] == HUMAN and not state["hint_scores"]:
                            state["eval_step"] = -1
                            draw_all(surf, state["board"], fonts,
                                     state["hover_col"], state["game_over"], state["winner"],
                                     state["winning_cells"], HUMAN, state["player_scores"],
                                     state["anim_offset"], state["col_scores"], state["chosen_col"],
                                     state["eval_step"], state["turn_log"],
                                     state["hint_scores"], state["hint_chosen_col"], state["active_tab"])
                            
                            h_scores = compute_col_scores(state["board"], is_ai=False)
                            state["hint_scores"] = h_scores
                            best_col, best_sc = minimax(state["board"], AI_DEPTH, -math.inf, math.inf, False)
                            state["hint_chosen_col"] = best_col
                            
                            animate_evaluation(surf, state["board"], fonts, state["hover_col"],
                                               False, None, [], state["player_scores"], state["anim_offset"],
                                               h_scores, best_col, state["turn_log"],
                                               turn=HUMAN, active_tab="HINT")
                            state["eval_step"] = COLS
                    continue
                
                if state["turn"] != HUMAN:
                    continue
                col = min(mx // SQ, COLS - 1)
                board = state["board"]

                if is_valid_location(board, col):
                    row = get_next_open_row(board, col)
                    drop_piece(board, row, col, HUMAN)

                    n = len(state["turn_log"]) + 1
                    state["turn_log"].append({
                        "text":  f"Turn {n}: YOU  → Col {col}",
                        "color": HUMAN_C,
                    })

                    state["hint_scores"] = {}
                    state["hint_chosen_col"] = None
                    state["active_tab"] = "AI"

                    if winning_move(board, HUMAN):
                        state["game_over"]     = True
                        state["winner"]        = HUMAN
                        state["winning_cells"] = get_winning_cells(board, HUMAN)
                        state["player_scores"][HUMAN] += 1
                        state["turn_log"].append(
                            {"text": "🎉 YOU WIN!", "color": HUMAN_C})
                    else:
                        state["turn"] = AI

        # ── AI turn ─────────────────────────────────────────────
        if state["turn"] == AI and not state["game_over"]:
            board = state["board"]

            # 1. Show "thinking" frame
            state["eval_step"]  = -1
            state["col_scores"] = {}
            state["chosen_col"] = None
            draw_all(surf, board, fonts,
                     state["hover_col"], False, None, [],
                     AI, state["player_scores"], state["anim_offset"],
                     {}, None, -1, state["turn_log"],
                     state["hint_scores"], state["hint_chosen_col"], state["active_tab"])

            # 2. Compute column scores (the minimax evaluation)
            col_scores = compute_col_scores(board, is_ai=True)
            state["col_scores"] = col_scores

            # 3. Find best column (full depth)
            best_col, best_sc = minimax(board, AI_DEPTH,
                                        -math.inf, math.inf, True)
            state["chosen_col"] = best_col

            # 4. Animate evaluation — reveal one card at a time
            animate_evaluation(surf, board, fonts,
                                state["hover_col"], False, None, [],
                                state["player_scores"], state["anim_offset"],
                                col_scores, best_col, state["turn_log"],
                                turn=AI, active_tab="AI")

            # 5. Set eval_step to "done" so all cards show + best banner
            state["eval_step"] = COLS

            # 6. Drop the piece
            if best_col is not None and is_valid_location(board, best_col):
                row = get_next_open_row(board, best_col)
                drop_piece(board, row, best_col, AI)

                n = len(state["turn_log"]) + 1
                state["turn_log"].append({
                    "text":  (f"Turn {n}: AI   → Col {best_col}"
                              f"  [{score_label(best_sc)}]"),
                    "color": AI_C,
                })

                if winning_move(board, AI):
                    state["game_over"]     = True
                    state["winner"]        = AI
                    state["winning_cells"] = get_winning_cells(board, AI)
                    state["player_scores"][AI] += 1
                    state["turn_log"].append(
                        {"text": "🤖 AI WINS!", "color": AI_C})
                elif not get_valid_locations(board):
                    state["game_over"] = True
                    state["winner"]    = None
                    state["turn_log"].append(
                        {"text": "🤝 DRAW!", "color": TEXT_C})

            state["turn"] = HUMAN

        # ── Draw frame ──────────────────────────────────────────
        if not state["game_over"] and not get_valid_locations(state["board"]):
            state["game_over"] = True
            state["winner"]    = None

        draw_all(surf, state["board"], fonts,
                 state["hover_col"], state["game_over"],
                 state["winner"],    state["winning_cells"],
                 state["turn"],      state["player_scores"],
                 state["anim_offset"],
                 state["col_scores"], state["chosen_col"],
                 state["eval_step"], state["turn_log"],
                 state.get("hint_scores", {}), state.get("hint_chosen_col", None), state.get("active_tab", "AI"))

    pygame.quit()


if __name__ == "__main__":
    main()