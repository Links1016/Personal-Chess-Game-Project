import pygame
import os
import random
os.chdir(os.path.dirname(os.path.abspath(__file__)))
pygame.mixer.init()

move_sound = pygame.mixer.Sound("move-self.mp3")
capture_sound = pygame.mixer.Sound("capture.mp3")
check_sound = pygame.mixer.Sound("move-check.mp3")
#Settings for game
board_width = 640
side_panel_width = 220
width, height = board_width + side_panel_width, 700
rows, cols = 8, 8
square_size = board_width // cols

#Colors
white = (240, 217, 181)
brown = (181, 136, 99)

AI_ENABLED = True
AI_COLOR = 'b'
AI_DIFFICULTY = 'easy'   # 'easy', 'medium', or 'hard'
AI_DELAY_MS = 1500

dark_bg = (30, 30, 30)
button_color = (70, 70, 70)
hover_color = (110, 110, 110)
selected_color = (40, 120, 40)
text_color = (255, 255, 255)

piece_values = {
    'P': 100,
    'N': 320,
    'B': 330,
    'R': 500,
    'Q': 900,
    'K': 20000,
}

piece_images = {}
piece_name_map = {
    "bB": "black-bishop", "bK": "black-king", "bN": "black-knight",
    "bP": "black-pawn", "bQ": "black-queen", "bR": "black-rook",
    "wB": "white-bishop", "wK": "white-king", "wN": "white-knight",
    "wP": "white-pawn", "wQ": "white-queen", "wR": "white-rook"
}

def load_images():
    for code, name in piece_name_map.items():
        img = pygame.image.load(f"{name}.png")
        piece_images[code] = pygame.transform.scale(img, (square_size, square_size))

def create_board():
    board = [[None] * 8 for _ in range(8)]
    for col in range(8):
        board[1][col] = "bP"
        board[6][col] = "wP"
    pieces = ["R", "N", "B", "Q", "K", "B", "N", "R"]
    for col, piece in enumerate(pieces):
        board[0][col] = f"b{piece}"
        board[7][col] = f"w{piece}"
    return board

def valid_pawn_move(board, from_row, from_col, to_row, to_col, turn, en_passant_target=None):
    direction = 1 if turn == 'b' else -1
    start_row = 1 if turn == 'b' else 6
    #normal moves
    if to_col == from_col and to_row == from_row + direction:
        if board[to_row][to_col] is None:
            return True
    #2 square start
    if to_col == from_col and from_row == start_row and to_row == from_row + direction * 2:
        if board[to_row][to_col] is None and board[from_row + direction][to_col] is None:
            return True
    #capture diag
    if to_row == from_row + direction and abs(to_col - from_col) == 1:
        if board[to_row][to_col] is not None and board[to_row][to_col][0] != turn:
            return True
    if en_passant_target is not None and (to_row, to_col) == en_passant_target:
        side_piece = board[from_row][to_col]
        if side_piece is not None and side_piece[1] == 'P' and side_piece[0] != turn:
            return True
        
    return False

def valid_rook_move(board, from_row, from_col, to_row, to_col, turn):
    if from_row != to_row and from_col != to_col:
        return False
    if from_row == to_row:
        step = 1 if to_col > from_col else -1
        for col in range(from_col + step, to_col, step):
            if board[from_row][col] is not None:
                return False
    if from_col == to_col:
        step = 1 if to_row > from_row else -1
        for row in range(from_row + step, to_row, step):
            if board[row][from_col] is not None:
                return False
    if board[to_row][to_col] is not None and board[to_row][to_col][0] == turn:
        return False
    return True

def valid_bishop_move(board, from_row, from_col, to_row, to_col, turn):
    if abs(to_row - from_row) != abs(to_col - from_col):
        return False
    row_step = 1 if to_row > from_row else -1
    col_step = 1 if to_col > from_col else -1
    row, col = from_row + row_step, from_col + col_step
    while row != to_row and col != to_col:
        if board[row][col] is not None:
            return False
        row += row_step
        col += col_step
    if board[to_row][to_col] is not None and board[to_row][to_col][0] == turn:
        return False
    return True

def valid_knight_move(board, from_row, from_col, to_row, to_col, turn):
    row_diff = abs(to_row - from_row)
    col_diff = abs(to_col - from_col)
    if not ((row_diff == 2 and col_diff == 1) or (row_diff == 1 and col_diff == 2)):
        return False
    if board[to_row][to_col] is not None and board[to_row][to_col][0] == turn:
        return False
    return True

def valid_queen_move(board, from_row, from_col, to_row, to_col, turn):
    if valid_rook_move(board, from_row, from_col, to_row, to_col, turn):
        return True
    if valid_bishop_move(board, from_row, from_col, to_row, to_col, turn):
        return True
    return False

def valid_king_move(board, from_row, from_col, to_row, to_col, turn):
    if abs(to_row - from_row) > 1 or abs(to_col - from_col) > 1:
        return False
    if board[to_row][to_col] is not None and board[to_row][to_col][0] == turn:
        return False
    return True

def in_check(board, turn):
    king = 'wK' if turn == 'w' else 'bK'
    king_row, king_col = None, None
    for row in range(rows):
        for col in range(cols):
            if board[row][col] == king:
                king_row, king_col = row, col
                break
        if king_row is not None:
            break
    enemy = 'b' if turn == 'w' else 'w'
    for row in range(rows):
        for col in range(cols):
            piece = board[row][col]
            if piece is not None and piece[0] == enemy:
                piece_type = piece[1]
                if piece_type == 'P' and valid_pawn_move(board, row, col, king_row, king_col, enemy, None):
                    return True
                elif piece_type == 'R' and valid_rook_move(board, row, col, king_row, king_col, enemy):
                    return True
                elif piece_type == 'B' and valid_bishop_move(board, row, col, king_row, king_col, enemy):
                    return True
                elif piece_type == 'N' and valid_knight_move(board, row, col, king_row, king_col, enemy):
                    return True
                elif piece_type == 'Q' and valid_queen_move(board, row, col, king_row, king_col, enemy):
                    return True
                elif piece_type == 'K' and valid_king_move(board, row, col, king_row, king_col, enemy):
                    return True
    return False

def in_checkmate(board, turn):
    if not in_check(board, turn):
        return False

    temp_rights = {
        'wK': True, 'wR_left': True, 'wR_right': True,
        'bK': True, 'bR_left': True, 'bR_right': True,
    }

    legal_moves = get_all_legal_moves(board, turn, temp_rights, None)
    return len(legal_moves) == 0

def in_stalemate(board, turn):
    if in_check(board, turn):
        return False

    temp_rights = {
        'wK': True, 'wR_left': True, 'wR_right': True,
        'bK': True, 'bR_left': True, 'bR_right': True,
    }

    legal_moves = get_all_legal_moves(board, turn, temp_rights, None)
    return len(legal_moves) == 0

def check_pawn_promo(board):
    for col in range(cols):
        if board[0][col] == 'wP':
            return (0, col, 'w')
        if board[7][col] == 'bP':
            return (7, col, 'b')
    return None

def draw_promo(screen, promo_info):
    options = ['Q', 'R', 'B', 'N']
    color = promo_info[2]
    pygame.draw.rect(screen, (200, 200, 200), (width // 2 - 160, height // 2 - 40, 320, 80))
    for i, piece in enumerate(options):
        code = color + piece
        img = piece_images[code]
        screen.blit(img, (width // 2 - 160 + i * 80, height // 2 - 40))

def handle_promo_click(pos, promo_info, board):
    options = ['Q', 'R', 'B', 'N']
    x, y = pos
    box_x = width // 2 - 160
    box_y = height // 2 - 40
    if box_y <= y <= box_y + 80:
        for i, piece in enumerate(options):
            if box_x + i * 80 <= x <= box_x + i * 80 + 80:
                row, col, color = promo_info
                board[row][col] = color + piece
                return True
    return False

def valid_castling(board, turn, castling_rights, side):
    row = 7 if turn == 'w' else 0
    king_col = 4
    if not castling_rights[turn + 'K']:
        return False
    if side == 'left':
        if not castling_rights[turn + 'R_left']:
            return False
        if board[row][1] or board[row][2] or board[row][3]:
            return False
        for col in [4, 3, 2]:
            temp = [r[:] for r in board]
            temp[row][king_col] = None
            temp[row][col] = turn + 'K'
            if in_check(temp, turn):
                return False
    if side == 'right':
        if not castling_rights[turn + 'R_right']:
            return False
        if board[row][5] or board[row][6]:
            return False
        for col in [4, 5, 6]:
            temp = [r[:] for r in board]
            temp[row][king_col] = None
            temp[row][col] = turn + 'K'
            if in_check(temp, turn):
                return False
    return True

def try_move(board, from_row, from_col, to_row, to_col, turn, castling_rights, en_passant_target):
    piece = board[from_row][from_col]
    if piece is None or piece[0] != turn:
        return False, turn, en_passant_target

    piece_type = piece[1]
    valid = False
    is_en_passant = False

    if piece_type == 'P':
        valid = valid_pawn_move(
            board, from_row, from_col, to_row, to_col, turn, en_passant_target
        )
        if valid and board[to_row][to_col] is None and from_col != to_col:
            is_en_passant = True

    elif piece_type == 'R':
        valid = valid_rook_move(board, from_row, from_col, to_row, to_col, turn)
    elif piece_type == 'B':
        valid = valid_bishop_move(board, from_row, from_col, to_row, to_col, turn)
    elif piece_type == 'N':
        valid = valid_knight_move(board, from_row, from_col, to_row, to_col, turn)
    elif piece_type == 'Q':
        valid = valid_queen_move(board, from_row, from_col, to_row, to_col, turn)
    elif piece_type == 'K':
        valid = valid_king_move(board, from_row, from_col, to_row, to_col, turn)

    if not valid:
        return False, turn, en_passant_target

    captured = board[to_row][to_col]
    ep_captured_piece = None
    ep_capture_row = None
    ep_capture_col = None

    board[from_row][from_col] = None
    board[to_row][to_col] = piece

    if is_en_passant:
        ep_capture_row = from_row
        ep_capture_col = to_col
        ep_captured_piece = board[ep_capture_row][ep_capture_col]
        board[ep_capture_row][ep_capture_col] = None

    if in_check(board, turn):
        board[from_row][from_col] = piece
        board[to_row][to_col] = captured
        if is_en_passant:
            board[ep_capture_row][ep_capture_col] = ep_captured_piece
        return False, turn, en_passant_target

    # update castling rights
    if piece_type == 'K':
        castling_rights[turn + 'K'] = False
    elif piece_type == 'R':
        if from_col == 0:
            castling_rights[turn + 'R_left'] = False
        elif from_col == 7:
            castling_rights[turn + 'R_right'] = False

    # if a rook gets captured on its original square, remove that castling right too
    if captured == 'wR':
        if to_row == 7 and to_col == 0:
            castling_rights['wR_left'] = False
        elif to_row == 7 and to_col == 7:
            castling_rights['wR_right'] = False
    elif captured == 'bR':
        if to_row == 0 and to_col == 0:
            castling_rights['bR_left'] = False
        elif to_row == 0 and to_col == 7:
            castling_rights['bR_right'] = False

    # set en passant target only after a two-square pawn move
    new_en_passant_target = None
    if piece_type == 'P' and abs(to_row - from_row) == 2:
        new_en_passant_target = ((from_row + to_row) // 2, from_col)

    next_turn = 'b' if turn == 'w' else 'w'
    return True, next_turn, new_en_passant_target

def copy_board(board):
    return [r[:] for r in board]

def is_valid_move(board, from_row, from_col, to_row, to_col, turn, en_passant_target):
    piece = board[from_row][from_col]
    if piece is None or piece[0] != turn:
        return False

    piece_type = piece[1]

    if piece_type == 'P':
        return valid_pawn_move(board, from_row, from_col, to_row, to_col, turn, en_passant_target)
    if piece_type == 'R':
        return valid_rook_move(board, from_row, from_col, to_row, to_col, turn)
    if piece_type == 'B':
        return valid_bishop_move(board, from_row, from_col, to_row, to_col, turn)
    if piece_type == 'N':
        return valid_knight_move(board, from_row, from_col, to_row, to_col, turn)
    if piece_type == 'Q':
        return valid_queen_move(board, from_row, from_col, to_row, to_col, turn)
    if piece_type == 'K':
        return valid_king_move(board, from_row, from_col, to_row, to_col, turn)

    return False

def make_move(board, from_row, from_col, to_row, to_col, turn, castling_rights, en_passant_target):
    piece = board[from_row][from_col]
    if piece is None or piece[0] != turn:
        return False, turn, en_passant_target

    piece_type = piece[1]

    # castling
    if piece_type == 'K' and from_col == 4 and abs(to_col - from_col) == 2 and from_row == to_row:
        side = 'left' if to_col == 2 else 'right'
        if valid_castling(board, turn, castling_rights, side):
            row = 7 if turn == 'w' else 0
            if side == 'left':
                board[row][4] = None
                board[row][2] = turn + 'K'
                board[row][0] = None
                board[row][3] = turn + 'R'
            else:
                board[row][4] = None
                board[row][6] = turn + 'K'
                board[row][7] = None
                board[row][5] = turn + 'R'

            castling_rights[turn + 'K'] = False
            castling_rights[turn + 'R_left'] = False
            castling_rights[turn + 'R_right'] = False
            return True, ('b' if turn == 'w' else 'w'), None

    if not is_valid_move(board, from_row, from_col, to_row, to_col, turn, en_passant_target):
        return False, turn, en_passant_target

    captured = board[to_row][to_col]
    is_en_passant = False
    ep_captured_piece = None
    ep_capture_row = None
    ep_capture_col = None

    if piece_type == 'P' and from_col != to_col and board[to_row][to_col] is None:
        is_en_passant = True
        ep_capture_row = from_row
        ep_capture_col = to_col
        ep_captured_piece = board[ep_capture_row][ep_capture_col]

    board[from_row][from_col] = None
    board[to_row][to_col] = piece

    if is_en_passant:
        board[ep_capture_row][ep_capture_col] = None

    if in_check(board, turn):
        board[from_row][from_col] = piece
        board[to_row][to_col] = captured
        if is_en_passant:
            board[ep_capture_row][ep_capture_col] = ep_captured_piece
        return False, turn, en_passant_target

    if piece_type == 'K':
        castling_rights[turn + 'K'] = False
    elif piece_type == 'R':
        if from_row == (7 if turn == 'w' else 0):
            if from_col == 0:
                castling_rights[turn + 'R_left'] = False
            elif from_col == 7:
                castling_rights[turn + 'R_right'] = False

    # rook captured on home square
    if captured == 'wR':
        if to_row == 7 and to_col == 0:
            castling_rights['wR_left'] = False
        elif to_row == 7 and to_col == 7:
            castling_rights['wR_right'] = False
    elif captured == 'bR':
        if to_row == 0 and to_col == 0:
            castling_rights['bR_left'] = False
        elif to_row == 0 and to_col == 7:
            castling_rights['bR_right'] = False

    new_en_passant_target = None
    if piece_type == 'P' and abs(to_row - from_row) == 2:
        new_en_passant_target = ((from_row + to_row) // 2, from_col)

    next_turn = 'b' if turn == 'w' else 'w'
    return True, next_turn, new_en_passant_target

def get_all_legal_moves(board, turn, castling_rights, en_passant_target):
    moves = []

    for from_row in range(rows):
        for from_col in range(cols):
            piece = board[from_row][from_col]
            if piece is None or piece[0] != turn:
                continue

            for to_row in range(rows):
                for to_col in range(cols):
                    temp_board = copy_board(board)
                    temp_rights = castling_rights.copy()
                    moved, _, _ = make_move(
                        temp_board, from_row, from_col, to_row, to_col,
                        turn, temp_rights, en_passant_target
                    )
                    if moved:
                        moves.append((from_row, from_col, to_row, to_col))

    return moves

def evaluate_board(board):
    score = 0
    for row in range(rows):
        for col in range(cols):
            piece = board[row][col]
            if piece is None:
                continue
            value = piece_values[piece[1]]
            if piece[0] == 'b':
                score += value
            else:
                score -= value
    return score

def evaluate_position(board, turn, castling_rights, en_passant_target):
    if in_checkmate(board, 'w'):
        return 100000
    if in_checkmate(board, 'b'):
        return -100000
    if in_stalemate(board, 'w') or in_stalemate(board, 'b'):
        return 0

    return evaluate_board(board)

def minimax(board, turn, castling_rights, en_passant_target, depth, alpha, beta, maximizing):
    if depth == 0 or in_checkmate(board, 'w') or in_checkmate(board, 'b') or in_stalemate(board, 'w') or in_stalemate(board, 'b'):
        return evaluate_position(board, turn, castling_rights, en_passant_target), None

    legal_moves = get_all_legal_moves(board, turn, castling_rights, en_passant_target)
    if not legal_moves:
        return evaluate_position(board, turn, castling_rights, en_passant_target), None

    best_move = None

    if maximizing:
        best_score = -10**9
        for move in legal_moves:
            fr, fc, tr, tc = move
            temp_board = copy_board(board)
            temp_rights = castling_rights.copy()
            moved, next_turn, next_ep = make_move(
                temp_board, fr, fc, tr, tc, turn, temp_rights, en_passant_target
            )
            if not moved:
                continue

            score, _ = minimax(temp_board, next_turn, temp_rights, next_ep, depth - 1, alpha, beta, False)
            if score > best_score:
                best_score = score
                best_move = move
            alpha = max(alpha, best_score)
            if beta <= alpha:
                break

        return best_score, best_move

    else:
        best_score = 10**9
        for move in legal_moves:
            fr, fc, tr, tc = move
            temp_board = copy_board(board)
            temp_rights = castling_rights.copy()
            moved, next_turn, next_ep = make_move(
                temp_board, fr, fc, tr, tc, turn, temp_rights, en_passant_target
            )
            if not moved:
                continue

            score, _ = minimax(temp_board, next_turn, temp_rights, next_ep, depth - 1, alpha, beta, True)
            if score < best_score:
                best_score = score
                best_move = move
            beta = min(beta, best_score)
            if beta <= alpha:
                break

        return best_score, best_move

def choose_ai_move(board, turn, castling_rights, en_passant_target, difficulty):
    legal_moves = get_all_legal_moves(board, turn, castling_rights, en_passant_target)
    if not legal_moves:
        return None

    # easy = random
    if difficulty == 'easy':
        return random.choice(legal_moves)

    # medium = best one-ply move
    if difficulty == 'medium':
        best_move = None
        if turn == 'b':
            best_score = -10**9
            for move in legal_moves:
                fr, fc, tr, tc = move
                temp_board = copy_board(board)
                temp_rights = castling_rights.copy()
                moved, _, next_ep = make_move(
                    temp_board, fr, fc, tr, tc, turn, temp_rights, en_passant_target
                )
                if not moved:
                    continue
                score = evaluate_position(temp_board, turn, temp_rights, next_ep)
                if score > best_score:
                    best_score = score
                    best_move = move
        else:
            best_score = 10**9
            for move in legal_moves:
                fr, fc, tr, tc = move
                temp_board = copy_board(board)
                temp_rights = castling_rights.copy()
                moved, _, next_ep = make_move(
                    temp_board, fr, fc, tr, tc, turn, temp_rights, en_passant_target
                )
                if not moved:
                    continue
                score = evaluate_position(temp_board, turn, temp_rights, next_ep)
                if score < best_score:
                    best_score = score
                    best_move = move
        return best_move

    # hard = minimax
    depth = 2
    maximizing = (turn == 'b')
    _, best_move = minimax(
        board, turn, castling_rights.copy(), en_passant_target,
        depth, -10**9, 10**9, maximizing
    )
    return best_move

def get_valid_moves_for_piece(board, from_row, from_col, turn, castling_rights, en_passant_target):
    moves = []
    piece = board[from_row][from_col]

    if piece is None or piece[0] != turn:
        return moves

    for to_row in range(rows):
        for to_col in range(cols):
            temp_board = copy_board(board)
            temp_rights = castling_rights.copy()

            moved, _, _ = make_move(
                temp_board,
                from_row,
                from_col,
                to_row,
                to_col,
                turn,
                temp_rights,
                en_passant_target
            )

            if moved:
                moves.append((to_row, to_col))

    return moves

def handle_click(pos, board, selected, turn, castling_rights, en_passant_target):
    col = pos[0] // square_size
    row = pos[1] // square_size

    if row >= rows:
        return selected, turn, en_passant_target

    if selected is None:
        if board[row][col] is not None and board[row][col][0] == turn:
            return (row, col), turn, en_passant_target
        return None, turn, en_passant_target

    from_row, from_col = selected
    moved, turn, en_passant_target = make_move(
        board, from_row, from_col, row, col, turn, castling_rights, en_passant_target
    )

    return None, turn, en_passant_target

def draw_board(screen):
    for row in range(rows):
        for col in range(cols):
            if (row + col) % 2 == 0:
                color = white
            else:
                color = brown
            pygame.draw.rect(screen, color, (col * square_size, row * square_size, square_size, square_size))

def draw_highlight(screen, selected):
    if selected is not None:
        row, col = selected
        highlight = pygame.Surface((square_size, square_size), pygame.SRCALPHA)
        highlight.fill((220, 20, 60, 85))
        screen.blit(highlight, (col * square_size, row * square_size))

def draw_valid_moves(screen, valid_moves, board, selected=None, en_passant_target=None):
    for row, col in valid_moves:
        square_x = col * square_size
        square_y = row * square_size

        is_capture = board[row][col] is not None

        if (
            selected is not None
            and en_passant_target is not None
            and (row, col) == en_passant_target
        ):
            from_row, from_col = selected
            moving_piece = board[from_row][from_col]
            if (
                moving_piece is not None
                and moving_piece[1] == 'P'
                and from_col != col
            ):
                is_capture = True

        if not is_capture:
            dot = pygame.Surface((square_size, square_size), pygame.SRCALPHA)
            pygame.draw.circle(
                dot,
                (40, 40, 40, 140),
                (square_size // 2, square_size // 2),
                12
            )
            screen.blit(dot, (square_x, square_y))
        else:
            ring = pygame.Surface((square_size, square_size), pygame.SRCALPHA)
            pygame.draw.circle(
                ring,
                (40, 40, 40, 170),
                (square_size // 2, square_size // 2),
                square_size // 2 - 8,
                6
            )
            screen.blit(ring, (square_x, square_y))

def draw_pieces(screen, board, dragged_from=None, hidden_square=None):
    for row in range(rows):
        for col in range(cols):
            if dragged_from is not None and (row, col) == dragged_from:
                continue
            if hidden_square is not None and (row, col) == hidden_square:
                continue

            piece = board[row][col]
            if piece is not None:
                screen.blit(piece_images[piece], (col * square_size, row * square_size))

def draw_dragged_piece(screen, piece, mouse_pos):
    if piece is not None:
        x = mouse_pos[0] - square_size // 2
        y = mouse_pos[1] - square_size // 2
        screen.blit(piece_images[piece], (x, y))

def draw_restart(screen):
    font = pygame.font.SysFont('Georgia', 28)
    button_x = board_width + 30
    button_y = 650
    button_w = 160
    button_h = 42

    pygame.draw.rect(screen, (70, 70, 70), (button_x, button_y, button_w, button_h))
    text = font.render('Restart', True, (255, 255, 255))
    screen.blit(
        text,
        (button_x + button_w // 2 - text.get_width() // 2,
         button_y + button_h // 2 - text.get_height() // 2)
    )

def draw_button(screen, rect, text, font, mouse_pos, selected=False):
    color = selected_color if selected else button_color
    if rect.collidepoint(mouse_pos) and not selected:
        color = hover_color

    pygame.draw.rect(screen, color, rect, border_radius=12)
    label = font.render(text, True, text_color)
    screen.blit(
        label,
        (rect.centerx - label.get_width() // 2, rect.centery - label.get_height() // 2)
    )

def draw_start_screen(screen, selected_difficulty, selected_color_side):
    screen.fill(dark_bg)
    mouse_pos = pygame.mouse.get_pos()

    title_font = pygame.font.SysFont('Georgia', 52)
    subtitle_font = pygame.font.SysFont('Georgia', 28)
    button_font = pygame.font.SysFont('Georgia', 30)

    title = title_font.render('Chess', True, text_color)
    screen.blit(title, (width // 2 - title.get_width() // 2, 60))

    subtitle1 = subtitle_font.render('Choose difficulty', True, text_color)
    screen.blit(subtitle1, (width // 2 - subtitle1.get_width() // 2, 150))

    difficulty_buttons = {
        'easy': pygame.Rect(width // 2 - 110, 200, 220, 55),
        'medium': pygame.Rect(width // 2 - 110, 270, 220, 55),
        'hard': pygame.Rect(width // 2 - 110, 340, 220, 55),
    }

    for name, rect in difficulty_buttons.items():
        color = selected_color if selected_difficulty == name else button_color
        if rect.collidepoint(mouse_pos) and selected_difficulty != name:
            color = hover_color
        pygame.draw.rect(screen, color, rect, border_radius=12)
        label = button_font.render(name.title(), True, text_color)
        screen.blit(label, (rect.centerx - label.get_width() // 2, rect.centery - label.get_height() // 2))

    subtitle2 = subtitle_font.render('Choose your side', True, text_color)
    screen.blit(subtitle2, (width // 2 - subtitle2.get_width() // 2, 430))

    side_buttons = {
        'w': pygame.Rect(width // 2 - 150, 480, 130, 55),
        'b': pygame.Rect(width // 2 + 20, 480, 130, 55),
    }

    for side, rect in side_buttons.items():
        label_text = 'White' if side == 'w' else 'Black'
        color = selected_color if selected_color_side == side else button_color
        if rect.collidepoint(mouse_pos) and selected_color_side != side:
            color = hover_color
        pygame.draw.rect(screen, color, rect, border_radius=12)
        label = button_font.render(label_text, True, text_color)
        screen.blit(label, (rect.centerx - label.get_width() // 2, rect.centery - label.get_height() // 2))

    start_rect = pygame.Rect(width // 2 - 120, 580, 240, 60)
    ready = selected_difficulty is not None and selected_color_side is not None
    start_color = selected_color if ready else button_color
    if start_rect.collidepoint(mouse_pos) and not ready:
        start_color = hover_color
    pygame.draw.rect(screen, start_color, start_rect, border_radius=12)
    start_label = button_font.render('Start Game', True, text_color)
    screen.blit(start_label, (start_rect.centerx - start_label.get_width() // 2, start_rect.centery - start_label.get_height() // 2))

    pygame.display.flip()
    return difficulty_buttons, side_buttons, start_rect               

def draw_animated_piece(screen, piece, start_pos, end_pos, start_time, duration):
    elapsed = pygame.time.get_ticks() - start_time
    progress = min(elapsed / duration, 1)

    start_x = start_pos[1] * square_size
    start_y = start_pos[0] * square_size
    end_x = end_pos[1] * square_size
    end_y = end_pos[0] * square_size

    x = start_x + (end_x - start_x) * progress
    y = start_y + (end_y - start_y) * progress

    screen.blit(piece_images[piece], (x, y))

    return progress >= 1

def draw_captured_pieces(screen, white_captured, black_captured):
    title_font = pygame.font.SysFont('Georgia', 18)
    piece_size = 26
    panel_x = board_width + 15

    white_title = title_font.render('White captured', True, (255, 255, 255))
    black_title = title_font.render('Black captured', True, (255, 255, 255))

    screen.blit(white_title, (panel_x, 350))
    screen.blit(black_title, (panel_x, 470))

    for i, piece in enumerate(white_captured):
        x = panel_x + (i % 5) * 32
        y = 380 + (i // 5) * 32
        img = pygame.transform.scale(piece_images[piece], (piece_size, piece_size))
        screen.blit(img, (x, y))

    for i, piece in enumerate(black_captured):
        x = panel_x + (i % 5) * 32
        y = 500 + (i // 5) * 32
        img = pygame.transform.scale(piece_images[piece], (piece_size, piece_size))
        screen.blit(img, (x, y))

def draw_last_move(screen, last_move):
    if last_move is None:
        return

    highlight = pygame.Surface((square_size, square_size), pygame.SRCALPHA)
    highlight.fill((255, 255, 0, 80))  # yellow transparent

    (r1, c1), (r2, c2) = last_move

    screen.blit(highlight, (c1 * square_size, r1 * square_size))
    screen.blit(highlight, (c2 * square_size, r2 * square_size))

def draw_check_highlight(screen, board, turn):
    if not in_check(board, turn):
        return

    king = 'wK' if turn == 'w' else 'bK'

    for row in range(rows):
        for col in range(cols):
            if board[row][col] == king:
                highlight = pygame.Surface((square_size, square_size), pygame.SRCALPHA)
                highlight.fill((255, 0, 0, 100))
                screen.blit(highlight, (col * square_size, row * square_size))
                return

def draw_pause_menu(screen):
    
    small = pygame.transform.smoothscale(screen, (width // 8, height // 8))
    blur = pygame.transform.smoothscale(small, (width, height))
    screen.blit(blur, (0, 0))

    # dark overlay on top of blur
    overlay = pygame.Surface((width, height), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 120))
    screen.blit(overlay, (0, 0))

    
    font_big = pygame.font.SysFont('Georgia', 60)
    font = pygame.font.SysFont('Georgia', 30)

    title = font_big.render("Paused", True, (255, 255, 255))
    screen.blit(title, (width // 2 - title.get_width() // 2, 150))

    buttons = {
        "resume": pygame.Rect(width // 2 - 100, 300, 200, 50),
        "restart": pygame.Rect(width // 2 - 100, 370, 200, 50),
        "quit": pygame.Rect(width // 2 - 100, 440, 200, 50),
    }

    mouse_pos = pygame.mouse.get_pos()

    for name, rect in buttons.items():
        color = (100, 100, 100)
        if rect.collidepoint(mouse_pos):
            color = (150, 150, 150)

        pygame.draw.rect(screen, color, rect, border_radius=12)

        label = font.render(name.capitalize(), True, (255, 255, 255))
        screen.blit(
            label,
            (rect.centerx - label.get_width() // 2,
             rect.centery - label.get_height() // 2)
        )

    return buttons

def choose_game_settings(screen):
    selected_difficulty = None
    selected_color_side = None

    while True:
        difficulty_buttons, side_buttons, start_rect = draw_start_screen(
            screen, selected_difficulty, selected_color_side
        )

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                raise SystemExit

            if event.type == pygame.MOUSEBUTTONDOWN:
                pos = pygame.mouse.get_pos()

                for difficulty, rect in difficulty_buttons.items():
                    if rect.collidepoint(pos):
                        selected_difficulty = difficulty

                for side, rect in side_buttons.items():
                    if rect.collidepoint(pos):
                        selected_color_side = side

                if (
                    start_rect.collidepoint(pos)
                    and selected_difficulty is not None
                    and selected_color_side is not None
                ):
                    return selected_difficulty, selected_color_side

def reset_game():
    board = create_board()
    selected = None
    turn = 'w'
    promoting = None
    en_passant_target = None
    castling_rights = {
        'wK': True, 'wR_left': True, 'wR_right': True,
        'bK': True, 'bR_left': True, 'bR_right': True,
    }
    return board, selected, turn, promoting, castling_rights, en_passant_target

def to_chess_notation(fr, fc, tr, tc, piece, captured):
    files = ['a','b','c','d','e','f','g','h']

    move = ''

    # piece letter (no letter for pawn)
    if piece[1] != 'P':
        move += piece[1]

    # capture
    if captured is not None:
        if piece[1] == 'P':
            move += files[fc]
        move += 'x'

    move += files[tc] + str(8 - tr)

    return move

def draw_move_list(screen, move_list, scroll):
    panel_x = board_width + 10
    panel_y = 70
    panel_width = side_panel_width - 20
    panel_height = 260

    font = pygame.font.SysFont('Georgia', 18)

    pygame.draw.rect(screen, (35, 35, 35), (panel_x, panel_y, panel_width, panel_height))

    clip_rect = pygame.Rect(panel_x, panel_y, panel_width, panel_height)
    screen.set_clip(clip_rect)

    y = panel_y + 8 + scroll

    for i in range(0, len(move_list), 2):
        move_number = i // 2 + 1
        white_move = move_list[i]
        black_move = move_list[i + 1] if i + 1 < len(move_list) else ""

        text = f"{move_number}. {white_move}  {black_move}"
        label = font.render(text, True, (255, 255, 255))
        screen.blit(label, (panel_x + 8, y))
        y += 22

    screen.set_clip(None)

def main():
    pygame.init()
    load_images()
    screen = pygame.display.set_mode((width, height))
    pygame.display.set_caption("Chess")
    clock = pygame.time.Clock()

    ai_difficulty, player_color = choose_game_settings(screen)
    ai_color = 'b' if player_color == 'w' else 'w'

    board, selected, turn, promoting, castling_rights, en_passant_target = reset_game()
    valid_moves = []
    ai_turn_start = None
    white_captured = []
    black_captured = []
    move_list = []
    move_scroll = 0
    last_move = None
    paused = False

    mouse_pos = (0, 0)

    pressed_square = None
    pressed_piece = None
    press_pos = None

    dragging = False
    dragged_piece = None
    dragged_from = None

    animating = False
    animation_piece = None
    animation_start = None
    animation_end = None
    animation_start_time = 0
    ANIMATION_DURATION = 180

    DRAG_THRESHOLD = 10

    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    paused = not paused

            elif event.type == pygame.MOUSEWHEEL:
                move_scroll += event.y * 20
                max_scroll = 0
                min_scroll = -max(0, (len(move_list) // 2 + len(move_list) % 2) * 22 - 240)
                move_scroll = max(min_scroll, min(max_scroll, move_scroll))

            elif event.type == pygame.MOUSEBUTTONDOWN:
                pos = pygame.mouse.get_pos()
                mouse_pos = pos

                if paused:
                    buttons = draw_pause_menu(screen)

                    if buttons["resume"].collidepoint(pos):
                        paused = False

                    elif buttons["restart"].collidepoint(pos):
                        ai_difficulty, player_color = choose_game_settings(screen)
                        ai_color = 'b' if player_color == 'w' else 'w'
                        board, selected, turn, promoting, castling_rights, en_passant_target = reset_game()
                        valid_moves = []
                        ai_turn_start = None
                        white_captured = []
                        black_captured = []
                        move_list = []
                        move_scroll = 0
                        last_move = None
                        paused = False

                        pressed_square = None
                        pressed_piece = None
                        press_pos = None
                        dragging = False
                        dragged_piece = None
                        dragged_from = None

                        animating = False
                        animation_piece = None
                        animation_start = None
                        animation_end = None
                        animation_start_time = 0

                    elif buttons["quit"].collidepoint(pos):
                        running = False

                    continue

                if board_width + 30 <= pos[0] <= board_width + 190 and 650 <= pos[1] <= 692:
                    ai_difficulty, player_color = choose_game_settings(screen)
                    ai_color = 'b' if player_color == 'w' else 'w'
                    board, selected, turn, promoting, castling_rights, en_passant_target = reset_game()
                    valid_moves = []
                    ai_turn_start = None
                    white_captured = []
                    black_captured = []
                    move_list = []
                    move_scroll = 0
                    last_move = None

                    pressed_square = None
                    pressed_piece = None
                    press_pos = None
                    dragging = False
                    dragged_piece = None
                    dragged_from = None

                    animating = False
                    animation_piece = None
                    animation_start = None
                    animation_end = None
                    animation_start_time = 0

                elif promoting:
                    done = handle_promo_click(pos, promoting, board)
                    if done:
                        promoting = None

                elif turn == player_color and not animating:
                    col = pos[0] // square_size
                    row = pos[1] // square_size

                    if 0 <= row < rows and 0 <= col < cols:
                        piece = board[row][col]
                        pressed_square = (row, col)
                        press_pos = pos
                        pressed_piece = piece

            elif event.type == pygame.MOUSEMOTION:
                mouse_pos = pygame.mouse.get_pos()

                if paused:
                    continue

                if (
                    not dragging
                    and not animating
                    and press_pos is not None
                    and pressed_square is not None
                    and pressed_piece is not None
                    and pressed_piece[0] == turn
                    and turn == player_color
                ):
                    dx = mouse_pos[0] - press_pos[0]
                    dy = mouse_pos[1] - press_pos[1]

                    if dx * dx + dy * dy >= DRAG_THRESHOLD * DRAG_THRESHOLD:
                        dragging = True
                        dragged_piece = pressed_piece
                        dragged_from = pressed_square
                        selected = pressed_square

                        from_row, from_col = dragged_from
                        valid_moves = get_valid_moves_for_piece(
                            board, from_row, from_col, turn, castling_rights, en_passant_target
                        )

            elif event.type == pygame.MOUSEBUTTONUP:
                pos = pygame.mouse.get_pos()
                mouse_pos = pos

                if paused:
                    continue

                if promoting:
                    pass

                elif turn == player_color and not animating:
                    if dragging and dragged_from is not None:
                        to_col = pos[0] // square_size
                        to_row = pos[1] // square_size
                        from_row, from_col = dragged_from

                        if 0 <= to_row < rows and 0 <= to_col < cols:
                            moving_piece = board[from_row][from_col]
                            captured_piece = board[to_row][to_col]

                            if (
                                moving_piece is not None
                                and moving_piece[1] == 'P'
                                and from_col != to_col
                                and captured_piece is None
                            ):
                                captured_piece = board[from_row][to_col]

                            moved, turn, en_passant_target = make_move(
                                board,
                                from_row,
                                from_col,
                                to_row,
                                to_col,
                                turn,
                                castling_rights,
                                en_passant_target
                            )

                            if moved:
                                last_move = ((from_row, from_col), (to_row, to_col))

                                if captured_piece is not None:
                                    if captured_piece[0] == 'b':
                                        white_captured.append(captured_piece)
                                    else:
                                        black_captured.append(captured_piece)

                                if captured_piece is not None:
                                    capture_sound.play()
                                else:
                                    move_sound.play()

                                if in_checkmate(board, turn):
                                    checkmate_sound.play()
                                elif in_check(board, turn):
                                    check_sound.play()

                                notation = to_chess_notation(
                                    from_row, from_col, to_row, to_col, moving_piece, captured_piece
                                )
                                move_list.append(notation)

                                max_scroll = 0
                                min_scroll = -max(0, len(move_list) * 25 - 480)
                                move_scroll = max(min_scroll, min(max_scroll, move_scroll))

                                animating = True
                                animation_piece = moving_piece
                                animation_start = (from_row, from_col)
                                animation_end = (to_row, to_col)
                                animation_start_time = pygame.time.get_ticks()

                                promoting = check_pawn_promo(board)
                                valid_moves = []
                                selected = None
                                if turn == ai_color:
                                    ai_turn_start = pygame.time.get_ticks()
                            else:
                                selected = dragged_from
                                from_row, from_col = dragged_from
                                valid_moves = get_valid_moves_for_piece(
                                    board, from_row, from_col, player_color, castling_rights, en_passant_target
                                )

                    elif pressed_square is not None:
                        row, col = pressed_square

                        if 0 <= row < rows and 0 <= col < cols:
                            piece = board[row][col]

                            if selected is None:
                                if piece is not None and piece[0] == player_color and turn == player_color:
                                    selected = (row, col)
                                    valid_moves = get_valid_moves_for_piece(
                                        board, row, col, turn, castling_rights, en_passant_target
                                    )

                            else:
                                from_row, from_col = selected

                                if (row, col) == selected:
                                    selected = None
                                    valid_moves = []

                                elif piece is not None and piece[0] == player_color:
                                    selected = (row, col)
                                    valid_moves = get_valid_moves_for_piece(
                                        board, row, col, turn, castling_rights, en_passant_target
                                    )

                                else:
                                    moving_piece = board[from_row][from_col]
                                    captured_piece = board[row][col]

                                    if (
                                        moving_piece is not None
                                        and moving_piece[1] == 'P'
                                        and from_col != col
                                        and captured_piece is None
                                    ):
                                        captured_piece = board[from_row][col]

                                    moved, turn, en_passant_target = make_move(
                                        board,
                                        from_row,
                                        from_col,
                                        row,
                                        col,
                                        turn,
                                        castling_rights,
                                        en_passant_target
                                    )

                                    if moved:
                                        last_move = ((from_row, from_col), (row, col))

                                        if captured_piece is not None:
                                            if captured_piece[0] == 'b':
                                                white_captured.append(captured_piece)
                                            else:
                                                black_captured.append(captured_piece)

                                        if captured_piece is not None:
                                            capture_sound.play()
                                        else:
                                            move_sound.play()

                                        if in_checkmate(board, turn):
                                            checkmate_sound.play()
                                        elif in_check(board, turn):
                                            check_sound.play()

                                        notation = to_chess_notation(
                                            from_row, from_col, row, col, moving_piece, captured_piece
                                        )
                                        move_list.append(notation)

                                        max_scroll = 0
                                        min_scroll = -max(0, len(move_list) * 25 - 480)
                                        move_scroll = max(min_scroll, min(max_scroll, move_scroll))

                                        animating = True
                                        animation_piece = moving_piece
                                        animation_start = (from_row, from_col)
                                        animation_end = (row, col)
                                        animation_start_time = pygame.time.get_ticks()

                                        promoting = check_pawn_promo(board)
                                        selected = None
                                        valid_moves = []
                                        if turn == ai_color:
                                            ai_turn_start = pygame.time.get_ticks()
                                    else:
                                        valid_moves = get_valid_moves_for_piece(
                                            board, from_row, from_col, player_color, castling_rights, en_passant_target
                                        )

                pressed_square = None
                pressed_piece = None
                press_pos = None
                dragging = False
                dragged_piece = None
                dragged_from = None

        if paused:
            screen.fill((30, 30, 30))
            pygame.draw.rect(screen, (45, 45, 45), (board_width, 0, side_panel_width, height))

            draw_board(screen)
            draw_last_move(screen, last_move)
            draw_check_highlight(screen, board, turn)
            draw_highlight(screen, selected)
            draw_valid_moves(screen, valid_moves, board, selected, en_passant_target)

            hidden_square = animation_end if animating else None
            draw_pieces(screen, board, dragged_from if dragging else None, hidden_square)

            if animating and animation_piece is not None:
                draw_animated_piece(
                    screen,
                    animation_piece,
                    animation_start,
                    animation_end,
                    animation_start_time,
                    ANIMATION_DURATION
                )

            draw_dragged_piece(screen, dragged_piece if dragging else None, mouse_pos)
            draw_restart(screen)
            draw_captured_pieces(screen, white_captured, black_captured)
            draw_move_list(screen, move_list, move_scroll)

            info_font = pygame.font.SysFont('Georgia', 18)
            info_text = info_font.render(
                f'You: {"White" if player_color == "w" else "Black"} | AI: {ai_difficulty.title()}',
                True,
                (255, 255, 255)
            )
            screen.blit(info_text, (board_width + 15, 35))

            draw_pause_menu(screen)
            pygame.display.flip()
            clock.tick(60)
            continue

        if (
            AI_ENABLED
            and not promoting
            and turn == ai_color
            and not in_checkmate(board, turn)
            and not in_stalemate(board, turn)
        ):
            if not animating:
                if ai_turn_start is None:
                    ai_turn_start = pygame.time.get_ticks()

                if pygame.time.get_ticks() - ai_turn_start >= AI_DELAY_MS:
                    ai_move = choose_ai_move(
                        board, turn, castling_rights, en_passant_target, ai_difficulty
                    )
                    if ai_move is not None:
                        fr, fc, tr, tc = ai_move
                        moving_piece = board[fr][fc]
                        captured_piece = board[tr][tc]

                        if (
                            moving_piece is not None
                            and moving_piece[1] == 'P'
                            and fc != tc
                            and captured_piece is None
                        ):
                            captured_piece = board[fr][tc]

                        moved, turn, en_passant_target = make_move(
                            board, fr, fc, tr, tc, turn, castling_rights, en_passant_target
                        )

                        if moved:
                            last_move = ((fr, fc), (tr, tc))

                            if captured_piece is not None:
                                if captured_piece[0] == 'b':
                                    white_captured.append(captured_piece)
                                else:
                                    black_captured.append(captured_piece)

                            if captured_piece is not None:
                                capture_sound.play()
                            else:
                                move_sound.play()

                            if in_checkmate(board, turn):
                                checkmate_sound.play()
                            elif in_check(board, turn):
                                check_sound.play()

                            notation = to_chess_notation(
                                fr, fc, tr, tc, moving_piece, captured_piece
                            )
                            move_list.append(notation)

                            max_scroll = 0
                            min_scroll = -max(0, len(move_list) * 25 - 480)
                            move_scroll = max(min_scroll, min(max_scroll, move_scroll))

                            animating = True
                            animation_piece = moving_piece
                            animation_start = (fr, fc)
                            animation_end = (tr, tc)
                            animation_start_time = pygame.time.get_ticks()

                            promoting = check_pawn_promo(board)
                            valid_moves = []
                            selected = None

                    ai_turn_start = None
        else:
            ai_turn_start = None

        screen.fill((30, 30, 30))
        pygame.draw.rect(screen, (45, 45, 45), (board_width, 0, side_panel_width, height))

        draw_board(screen)
        draw_last_move(screen, last_move)
        draw_check_highlight(screen, board, turn)
        draw_highlight(screen, selected)
        draw_valid_moves(screen, valid_moves, board, selected, en_passant_target)

        hidden_square = animation_end if animating else None
        draw_pieces(screen, board, dragged_from if dragging else None, hidden_square)

        if animating and animation_piece is not None:
            finished = draw_animated_piece(
                screen,
                animation_piece,
                animation_start,
                animation_end,
                animation_start_time,
                ANIMATION_DURATION
            )
            if finished:
                animating = False
                animation_piece = None
                animation_start = None
                animation_end = None
                animation_start_time = 0

        draw_dragged_piece(screen, dragged_piece if dragging else None, mouse_pos)
        draw_restart(screen)
        draw_captured_pieces(screen, white_captured, black_captured)
        draw_move_list(screen, move_list, move_scroll)

        info_font = pygame.font.SysFont('Georgia', 18)
        info_text1 = info_font.render(
            f'You: {"White" if player_color == "w" else "Black"}',
            True,
            (255, 255, 255)
        )
        info_text2 = info_font.render(
            f'AI: {ai_difficulty.title()}',
            True,
            (255, 255, 255)
        )
        screen.blit(info_text1, (board_width + 20, 540))
        screen.blit(info_text2, (board_width + 20, 565))

        if promoting:
            draw_promo(screen, promoting)
        elif in_checkmate(board, turn):
            winner = 'Black' if turn == 'w' else 'White'
            font = pygame.font.SysFont('Georgia', 64)
            text = font.render(f'{winner} wins!', True, (255, 0, 0))
            screen.blit(text, (board_width // 2 - text.get_width() // 2, height // 2 - text.get_height() // 2))
        elif in_stalemate(board, turn):
            font = pygame.font.SysFont('Georgia', 64)
            text = font.render('Stalemate! Draw!', True, (0, 0, 255))
            screen.blit(text, (board_width // 2 - text.get_width() // 2, height // 2 - text.get_height() // 2))

        pygame.display.flip()
        clock.tick(120)

    pygame.quit()

main()
