import re

with open("connect4.py", "r") as f:
    text = f.read()

# 1. Update reset function
text = text.replace("""    def reset(keep_scores=None):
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
            eval_step     = -1,
            turn_log      = [],
        )""", """    def reset(keep_scores=None):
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
        )""")

# 2. Update compute_col_scores
text = text.replace("""def compute_col_scores(board):
    \"\"\"
    Return a dict  col → score  for every valid root column.
    This gives us the 'one-level' decision scores shown in the panel.
    \"\"\"
    scores = {}
    for col in get_valid_locations(board):
        row = get_next_open_row(board, col)
        tmp = board.copy()
        drop_piece(tmp, row, col, AI)
        _, sc = minimax(tmp, AI_DEPTH - 1, -math.inf, math.inf, False)
        scores[col] = sc
    return scores""", """def compute_col_scores(board, is_ai=True):
    scores = {}
    piece = AI if is_ai else HUMAN
    next_is_maximizing = False if is_ai else True
    for col in get_valid_locations(board):
        row = get_next_open_row(board, col)
        tmp = board.copy()
        drop_piece(tmp, row, col, piece)
        _, sc = minimax(tmp, AI_DEPTH - 1, -math.inf, math.inf, next_is_maximizing)
        scores[col] = sc
    return scores""")

# 3. Update draw_panel signature and tabs
old_panel_start = """def draw_panel(surf, fonts, col_scores, chosen_col,
               eval_step, turn_log, turn, game_over):
    \"\"\"
    Clean, card-based Minimax decision panel.

    Sections (top → bottom):
      1. Panel title + MAX/MIN concept badges
      2. "How it works" one-liner
      3. Column evaluation cards  (animated, one-by-one)
      4. Best move banner
      5. Turn history log
    \"\"\"
    fn_tiny, fn_small, fn_large, fn_title = fonts
    ox = BOARD_W   # left edge of panel

    # ── Panel background ────────────────────────────────────────
    pygame.draw.rect(surf, BG_PANEL, (ox, 0, PANEL_W, WIN_H))
    pygame.draw.line(surf, BORDER, (ox, 0), (ox, WIN_H), 2)

    pad  = 14
    y    = 10
    iw   = PANEL_W - pad * 2    # inner width

    # ── 1. Panel title ──────────────────────────────────────────
    title = fn_large.render("MINIMAX DECISIONS", True, TEXT_C)
    surf.blit(title, (ox + PANEL_W//2 - title.get_width()//2, y))
    y += title.get_height() + 6

    # MAX / MIN badge row
    bw = (iw - 8) // 2
    for label, desc, clr in [
        ("MAX = AI",    "picks HIGHEST score", GOOD_C),
        ("MIN = YOU",   "picks LOWEST score",  BAD_C),
    ]:
        bx = ox + pad if label.startswith("MAX") else ox + pad + bw + 8
        badge_rect = pygame.Rect(bx, y, bw, 38)
        rounded_rect(surf, (25, 38, 60), badge_rect, r=8,
                     border_color=clr, border_w=2)
        lbl = fn_small.render(label, True, clr)
        sub = fn_tiny.render(desc, True, DIM_C)
        surf.blit(lbl, (bx + bw//2 - lbl.get_width()//2, y + 3))
        surf.blit(sub, (bx + bw//2 - sub.get_width()//2, y + 21))
    y += 46

    pygame.draw.line(surf, BORDER, (ox + pad, y), (ox + PANEL_W - pad, y), 1)
    y += 8"""

new_panel_start = """def draw_panel(surf, fonts, col_scores, chosen_col,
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
    y += 8"""
text = text.replace(old_panel_start, new_panel_start)


# Update Variables mapping in draw_panel
text = text.replace("""    heading_txt = "Evaluating moves…" if (turn == AI and not game_over
                                          and eval_step >= 0
                                          and eval_step < COLS) else \\
                  "Move Scores:"

    card_h  = 42
    card_gap = 6
    valid_cols = [c for c in range(COLS) if col_scores.get(c) is not None] \\
                 if col_scores else []

    # How many to show
    if eval_step < 0 or not col_scores:
        show_up_to = COLS   # show all (idle state)
    else:
        show_up_to = eval_step  # animated reveal

    for c in range(COLS):
        sc       = col_scores.get(c) if col_scores else None
        is_best  = (c == chosen_col and chosen_col is not None)
        is_curr  = (col_scores is not None and c == eval_step)  # currently evaluating
        revealed = (col_scores is not None and c < show_up_to)""", """    show_scores = hint_scores if active_tab == "HINT" else col_scores
    show_best   = hint_chosen_col if active_tab == "HINT" else chosen_col
    is_active_eval = ((turn == AI and active_tab == "AI") or (turn == HUMAN and active_tab == "HINT"))

    heading_txt = "Evaluating moves…" if (is_active_eval and not game_over
                                          and eval_step >= 0
                                          and eval_step < COLS) else \\
                  "Move Scores:"

    card_h  = 42
    card_gap = 6
    valid_cols = [c for c in range(COLS) if show_scores.get(c) is not None] \\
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
        revealed = (show_scores is not None and c < show_up_to)""")


# Update best banner in draw_panel
text = text.replace("""    if chosen_col is not None and col_scores:
        pygame.draw.line(surf, BORDER,
                         (ox+pad, y), (ox+PANEL_W-pad, y), 1)
        y += 8
        banner = pygame.Rect(ox + pad, y, iw, 46)
        rounded_rect(surf, (40, 55, 20), banner, r=10,
                     border_color=BEST_C, border_w=2)
        bsc = col_scores.get(chosen_col)
        line1 = fn_large.render(f"✅  Best Move:  Column {chosen_col}", True, BEST_C)
        line2 = fn_tiny.render(
            f"Score: {score_label(bsc)}   |   AI picks the HIGHEST score  (MAX)",
            True, DIM_C)
        surf.blit(line1, (ox + PANEL_W//2 - line1.get_width()//2, y + 4))
        surf.blit(line2, (ox + PANEL_W//2 - line2.get_width()//2, y + 28))
        y += 54

    elif turn == HUMAN and not game_over:
        pygame.draw.line(surf, BORDER,
                         (ox+pad, y), (ox+PANEL_W-pad, y), 1)
        y += 8
        wait = pygame.Rect(ox + pad, y, iw, 40)
        rounded_rect(surf, (24, 34, 52), wait, r=10,
                     border_color=HUMAN_C, border_w=1)
        wt = fn_small.render("Waiting for your move…", True, HUMAN_C)
        surf.blit(wt, (ox + PANEL_W//2 - wt.get_width()//2, y + 10))
        y += 48""", """    if show_best is not None and show_scores:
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
        y += 48""")


# draw_all update
text = text.replace("""def draw_all(surf, board, fonts, hover_col, game_over, winner,
             winning_cells, turn, player_scores, anim_offset,
             col_scores, chosen_col, eval_step, turn_log):

    surf.fill(BG)

    draw_header(surf, fonts)
    draw_scores_tray(surf, player_scores, fonts, hover_col,
                     col_scores, chosen_col, anim_offset, turn, game_over)
    draw_grid(surf, board, winning_cells, anim_offset)
    draw_status(surf, turn, game_over, winner, player_scores, fonts)
    draw_panel(surf, fonts, col_scores, chosen_col,
               eval_step, turn_log, turn, game_over)""", """def draw_all(surf, board, fonts, hover_col, game_over, winner,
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
               hint_scores, hint_chosen_col, active_tab)""")

# animate_evaluation update
text = text.replace("""def animate_evaluation(surf, board, fonts, hover_col, game_over, winner,
                        winning_cells, player_scores, anim_offset,
                        col_scores, chosen_col, turn_log):""", """def animate_evaluation(surf, board, fonts, hover_col, game_over, winner,
                        winning_cells, player_scores, anim_offset,
                        col_scores, chosen_col, turn_log,
                        turn=AI, active_tab="AI"):""")

text = text.replace("""            # eval_step = step means "currently evaluating column step"
            # After all cols, eval_step = COLS (no current)
            draw_all(surf, board, fonts, hover_col, False, None, [],
                     AI, player_scores, anim_offset,
                     col_scores, chosen_col if step >= COLS else None,
                     step, turn_log)""", """            if active_tab == "AI":
                draw_all(surf, board, fonts, hover_col, False, None, [],
                         turn, player_scores, anim_offset,
                         col_scores, chosen_col if step >= COLS else None,
                         step, turn_log, {}, None, active_tab)
            else:
                draw_all(surf, board, fonts, hover_col, False, None, [],
                         turn, player_scores, anim_offset,
                         {}, None,
                         step, turn_log, col_scores, chosen_col if step >= COLS else None, active_tab)""")


# main loop changes
text = text.replace("""            if (ev.type == pygame.MOUSEBUTTONDOWN
                    and not state["game_over"]
                    and state["turn"] == HUMAN):
                mx = ev.pos[0]
                if mx >= BOARD_W:
                    continue
                col = min(mx // SQ, COLS - 1)
                board = state["board"]""", """            if ev.type == pygame.MOUSEBUTTONDOWN and not state["game_over"]:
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
                board = state["board"]""")

text = text.replace("""                    if winning_move(board, HUMAN):
                        state["game_over"]     = True""", """                    state["hint_scores"] = {}
                    state["hint_chosen_col"] = None
                    state["active_tab"] = "AI"

                    if winning_move(board, HUMAN):
                        state["game_over"]     = True""")

text = text.replace("""            # 1. Show "thinking" frame
            state["eval_step"]  = -1
            state["col_scores"] = {}
            state["chosen_col"] = None
            draw_all(surf, board, fonts,
                     state["hover_col"], False, None, [],
                     AI, state["player_scores"], state["anim_offset"],
                     {}, None, -1, state["turn_log"])

            # 2. Compute column scores (the minimax evaluation)
            col_scores = compute_col_scores(board)""", """            # 1. Show "thinking" frame
            state["eval_step"]  = -1
            state["col_scores"] = {}
            state["chosen_col"] = None
            draw_all(surf, board, fonts,
                     state["hover_col"], False, None, [],
                     AI, state["player_scores"], state["anim_offset"],
                     {}, None, -1, state["turn_log"],
                     state["hint_scores"], state["hint_chosen_col"], state["active_tab"])

            # 2. Compute column scores (the minimax evaluation)
            col_scores = compute_col_scores(board, is_ai=True)""")

text = text.replace("""            # 4. Animate evaluation — reveal one card at a time
            animate_evaluation(surf, board, fonts,
                                state["hover_col"], False, None, [],
                                state["player_scores"], state["anim_offset"],
                                col_scores, best_col, state["turn_log"])""", """            # 4. Animate evaluation — reveal one card at a time
            animate_evaluation(surf, board, fonts,
                                state["hover_col"], False, None, [],
                                state["player_scores"], state["anim_offset"],
                                col_scores, best_col, state["turn_log"],
                                turn=AI, active_tab="AI")""")

text = text.replace("""        draw_all(surf, state["board"], fonts,
                 state["hover_col"], state["game_over"],
                 state["winner"],    state["winning_cells"],
                 state["turn"],      state["player_scores"],
                 state["anim_offset"],
                 state["col_scores"], state["chosen_col"],
                 state["eval_step"], state["turn_log"])""", """        draw_all(surf, state["board"], fonts,
                 state["hover_col"], state["game_over"],
                 state["winner"],    state["winning_cells"],
                 state["turn"],      state["player_scores"],
                 state["anim_offset"],
                 state["col_scores"], state["chosen_col"],
                 state["eval_step"], state["turn_log"],
                 state.get("hint_scores", {}), state.get("hint_chosen_col", None), state.get("active_tab", "AI"))""")

with open("connect4.py", "w") as f:
    f.write(text)

