# bead16_game.py
import tkinter as tk
from tkinter import messagebox, ttk
import time
import copy
import random
import math
import os
import sys
import pygame
from pygame import mixer
from dataclasses import dataclass, field
from typing import List, Dict, Tuple, Optional
from itertools import cycle

# Constants
PLAYER_1 = 1
PLAYER_2 = 2
EMPTY = 0
TIME_LIMIT = 90
ANIMATION_FRAMES = 10

# Board Configuration - Centered positions
POSITIONS = [
    (300, 100), (400, 100), (500, 100),          # Top row
    (350, 150), (400, 150), (450, 150),          # Second row
    (200, 200), (300, 200), (400, 200), (500, 200), (600, 200),  # Third row
    (200, 300), (300, 300), (400, 300), (500, 300), (600, 300),  # Middle row
    (200, 400), (300, 400), (400, 400), (500, 400), (600, 400),  # Fifth row
    (200, 500), (300, 500), (400, 500), (500, 500), (600, 500),  # Sixth row
    (200, 600), (300, 600), (400, 600), (500, 600), (600, 600),  # Seventh row
    (350, 650), (400, 650), (450, 650),          # Eighth row
    (300, 700), (400, 700), (500, 700)           # Bottom row
]

EDGES = {
    0: [1, 3], 1: [0, 2, 4], 2: [1, 5],
    3: [4, 8], 4: [3, 5, 8], 5: [4, 8],
    6: [7, 11, 12], 7: [6, 8, 12],
    8: [7, 9, 13, 12, 14], 9: [8, 10, 14], 10: [9, 15, 14],
    11:[6, 12, 16], 12:[6, 7, 8, 16, 17, 18, 11 , 13], 13:[12, 8, 14, 18],
    14:[8, 9, 10, 13, 15, 18, 19, 20], 15:[10, 14, 20],
    16:[11, 12, 17, 21, 22], 17:[12, 16, 18, 22],
    18:[12, 13, 14, 17, 19, 22, 23, 24], 19:[14, 18, 20, 24],
    20:[14, 15, 19, 24, 25],
    21:[16, 22, 26], 22:[16, 17, 18, 21, 23, 26, 27, 28],
    23:[18, 22, 24, 28], 24:[18, 19, 20, 23, 25, 28, 29, 30], 25:[20, 24, 30],
    26:[21, 22, 27], 27:[22, 26, 28],
    28:[22, 23, 24, 27, 29, 31, 32, 33], 29:[24, 28, 30], 30:[24, 25, 29],
    31:[28, 32, 34], 32:[28, 31, 33, 35], 33:[28, 32, 36],
    34:[31, 35], 35:[34, 32, 36], 36:[33, 35]
}

# Power base positions - no multi-jump allowed in these positions
POWER_BASE_P1 = {31, 32, 33, 34, 35, 36}  # Player 1's power base (bottom)
POWER_BASE_P2 = {0, 1, 2, 3, 4, 5}        # Player 2's power base (top)

# Resource handling for PyInstaller
def resource_path(relative_path):
    """ Get absolute path to resource, works for dev and for PyInstaller """
    try:
        # PyInstaller creates a temp folder and stores path in _MEIPASS
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")

    return os.path.join(base_path, relative_path)

@dataclass
class GameState:
    pieces: List[int]
    score: Dict[int, int]
    current_player: int
    last_move: Optional[Tuple[int, int]] = None
    frozen_pieces: Dict[int, int] = field(default_factory=dict)
    king_piece: Optional[int] = None  # Only one king piece at a time
    capture_counts: Dict[int, int] = field(default_factory=lambda: {PLAYER_1: 0, PLAYER_2: 0})
    consecutive_captures: Dict[int, int] = field(default_factory=lambda: {PLAYER_1: 0, PLAYER_2: 0})
    power_jump_available: Dict[int, bool] = field(default_factory=lambda: {PLAYER_1: False, PLAYER_2: False})
    power_jump_used: Dict[int, bool] = field(default_factory=lambda: {PLAYER_1: False, PLAYER_2: False})
    captures_this_turn: Dict[int, int] = field(default_factory=lambda: {PLAYER_1: 0, PLAYER_2: 0})
    last_capturing_piece: Optional[int] = None  # Track the last piece that made a capture


class SoundManager:
    def __init__(self):
        pygame.init()
        mixer.init()
        self.music_enabled = True
        self.sound_effects_enabled = True
        self.music_volume = 0.5
        self.sound_volume = 0.7
        
        # Sound file paths - using resource_path for PyInstaller
        self.sounds_dir = resource_path("sounds")
        self.background_music = os.path.join(self.sounds_dir, "background_music.mp3")
        self.move_sound_path = os.path.join(self.sounds_dir, "move_sound.wav")
        self.capture_sound_path = os.path.join(self.sounds_dir, "capture_sound.wav")
        self.button_sound_path = os.path.join(self.sounds_dir, "button_sound.wav")
        self.victory_sound_path = os.path.join(self.sounds_dir, "victory_sound.wav")
        
        # Initialize sound effects
        self.move_sound = None
        self.capture_sound = None
        self.button_sound = None
        self.victory_sound = None
        
        self.load_sounds()
    
    def load_sounds(self):
        try:
            # Create sounds directory if it doesn't exist
            if not os.path.exists(self.sounds_dir):
                os.makedirs(self.sounds_dir)
                print(f"Created sounds directory at {self.sounds_dir}")
                return
            
            # Load background music
            if os.path.exists(self.background_music):
                mixer.music.load(self.background_music)
            else:
                print(f"Background music file not found at {self.background_music}")
                self.music_enabled = False
            
            # Load sound effects
            self.move_sound = mixer.Sound(self.move_sound_path) if os.path.exists(self.move_sound_path) else None
            self.capture_sound = mixer.Sound(self.capture_sound_path) if os.path.exists(self.capture_sound_path) else None
            self.button_sound = mixer.Sound(self.button_sound_path) if os.path.exists(self.button_sound_path) else None
            self.victory_sound = mixer.Sound(self.victory_sound_path) if os.path.exists(self.victory_sound_path) else None
            
            # If any sound failed to load, disable sound effects
            if not all([self.move_sound, self.capture_sound, self.button_sound, self.victory_sound]):
                print("Some sound files are missing. Sound effects will be disabled.")
                print(f"Looking in directory: {os.path.abspath(self.sounds_dir)}")
                print(f"Files found: {os.listdir(self.sounds_dir)}")
                self.sound_effects_enabled = False
                
        except Exception as e:
            print(f"Error loading sounds: {e}")
            self.music_enabled = False
            self.sound_effects_enabled = False
    
    def play_background_music(self):
        if self.music_enabled:
            try:
                mixer.music.set_volume(self.music_volume)
                mixer.music.play(-1)  # -1 makes the music loop indefinitely
            except Exception as e:
                print(f"Error playing music: {e}")
                self.music_enabled = False
    
    def play_sound_effect(self, sound):
        if not self.sound_effects_enabled or sound is None:
            return
        try:
            sound.stop()  # Stop any previous instance of the sound
            sound.set_volume(self.sound_volume)
            sound.play()
        except Exception as e:
            print(f"Error playing sound effect: {e}")
            self.sound_effects_enabled = False
    
    def set_music_volume(self, volume):
        self.music_volume = volume
        if self.music_enabled:
            mixer.music.set_volume(volume)
    
    def set_sound_volume(self, volume):
        self.sound_volume = volume
        # Update volumes for all sound effects
        if self.move_sound:
            self.move_sound.set_volume(volume)
        if self.capture_sound:
            self.capture_sound.set_volume(volume)
        if self.button_sound:
            self.button_sound.set_volume(volume)
        if self.victory_sound:
            self.victory_sound.set_volume(volume)


class GameBoard:
    def __init__(self):
        self.nodes = POSITIONS
        self.edges = EDGES
        self.trap_zone1 = {12, 14}  # Player 1's trap zone
        self.trap_zone2 = {22, 24}  # Player 2's trap zone
        self.bahubali_zone = {13, 23}  # Bahubali zone positions
        self.reset()
    
    @property
    def trap_zones(self):
        """Return the appropriate trap zone for the current player"""
        if self.current_player == PLAYER_1:
            return self.trap_zone1
        else:
            return self.trap_zone2
    
    def reset(self):
        self.pieces = [PLAYER_2 if i < 16 else PLAYER_1 if i >= len(POSITIONS) - 16 else EMPTY 
                      for i in range(len(POSITIONS))]
        self.score = {PLAYER_1: 16, PLAYER_2: 16}
        self.current_player = PLAYER_1
        self.last_move = None
        self.move_stack = []
        self.legal_moves_cache = {}
        self.frozen_pieces = {}  # {position: turns_remaining}
        self.king_piece = None   # Position of current king piece (only one at a time)
        self.capture_counts = {PLAYER_1: 0, PLAYER_2: 0}
        self.consecutive_captures = {PLAYER_1: 0, PLAYER_2: 0}
        self.power_jump_available = {PLAYER_1: False, PLAYER_2: False}
        self.power_jump_used = {PLAYER_1: False, PLAYER_2: False}
        self.captures_this_turn = {PLAYER_1: 0, PLAYER_2: 0}
        self.last_capturing_piece = None
    
    def get_state(self) -> GameState:
        return GameState(
            pieces=copy.deepcopy(self.pieces),
            score=copy.deepcopy(self.score),
            current_player=self.current_player,
            last_move=self.last_move,
            frozen_pieces=copy.deepcopy(self.frozen_pieces),
            king_piece=self.king_piece,
            capture_counts=copy.deepcopy(self.capture_counts),
            consecutive_captures=copy.deepcopy(self.consecutive_captures),
            power_jump_available=copy.deepcopy(self.power_jump_available),
            power_jump_used=copy.deepcopy(self.power_jump_used),
            captures_this_turn=copy.deepcopy(self.captures_this_turn),
            last_capturing_piece=self.last_capturing_piece
        )
    
    def set_state(self, state: GameState):
        self.pieces = copy.deepcopy(state.pieces)
        self.score = copy.deepcopy(state.score)
        self.current_player = state.current_player
        self.last_move = state.last_move
        self.frozen_pieces = copy.deepcopy(state.frozen_pieces)
        self.king_piece = state.king_piece
        self.capture_counts = copy.deepcopy(state.capture_counts)
        self.consecutive_captures = copy.deepcopy(state.consecutive_captures)
        self.power_jump_available = copy.deepcopy(state.power_jump_available)
        self.power_jump_used = copy.deepcopy(state.power_jump_used)
        self.captures_this_turn = copy.deepcopy(state.captures_this_turn)
        self.last_capturing_piece = state.last_capturing_piece
    
    def legal_moves(self, index: int) -> List[int]:
        if index in self.legal_moves_cache:
            return self.legal_moves_cache[index]
            
        # Check if piece is frozen
        if index in self.frozen_pieces:
            return []
            
        moves = []
        is_king = index == self.king_piece
        player = self.pieces[index]
        
        # Check if piece is in its own trap zone
        in_own_trap = (player == PLAYER_1 and index in self.trap_zone1) or (player == PLAYER_2 and index in self.trap_zone2)
        
        # Regular moves
        for j in self.edges[index]:
            if self.pieces[j] == EMPTY:
                # For pieces in their own trap zone, only allow non-diagonal moves
                if in_own_trap:
                    # Determine if move is diagonal (simplified for this example)
                    x1, y1 = self.nodes[index]
                    x2, y2 = self.nodes[j]
                    if x1 != x2 and y1 != y2:  # Diagonal move
                        continue  # Skip diagonal moves in trap zone
                moves.append(j)
            elif self.pieces[j] != self.current_player and not in_own_trap:  # Can't capture from own trap zone
                # Calculate potential jump position
                dx = self.nodes[j][0] - self.nodes[index][0]
                dy = self.nodes[j][1] - self.nodes[index][1]
                nx = self.nodes[j][0] + dx
                ny = self.nodes[j][1] + dy
                
                try:
                    k = self.nodes.index((nx, ny))
                    if self.pieces[k] == EMPTY:
                        moves.append(k)
                except ValueError:
                    continue
        
        # King pieces can make extended moves (two steps in same direction)
        if is_king and not in_own_trap:
            for j in self.edges[index]:
                if self.pieces[j] == EMPTY:
                    # Check if we can continue in same direction
                    dx = self.nodes[j][0] - self.nodes[index][0]
                    dy = self.nodes[j][1] - self.nodes[index][1]
                    nx = self.nodes[j][0] + dx
                    ny = self.nodes[j][1] + dy
                    
                    try:
                        k = self.nodes.index((nx, ny))
                        if self.pieces[k] == EMPTY:
                            moves.append(k)
                    except ValueError:
                        continue
        
        self.legal_moves_cache[index] = moves
        return moves
    
    def make_move(self, start: int, end: int):
        self.move_stack.append(self.get_state())
        self.legal_moves_cache.clear()
        
        # Check for capture
        captured = False
        mx = (self.nodes[start][0] + self.nodes[end][0]) // 2
        my = (self.nodes[start][1] + self.nodes[end][1]) // 2
        if (mx, my) in self.nodes:
            mid = self.nodes.index((mx, my))
            if self.pieces[mid] == 3 - self.current_player:
                self.pieces[mid] = EMPTY
                self.score[3 - self.current_player] -= 1
                self.capture_counts[self.current_player] += 1
                self.consecutive_captures[self.current_player] += 1
                self.captures_this_turn[self.current_player] += 1
                captured = True
                self.last_capturing_piece = end  # Track the piece that made the capture
                
                # King piece rule: If a piece captures 3+ in one turn, it becomes king
                if self.captures_this_turn[self.current_player] >= 3 and self.king_piece is None:
                    self.king_piece = end  # Set the king piece to the new position
    
        # Move the piece
        self.pieces[end] = self.pieces[start]
        self.pieces[start] = EMPTY
        
        # If the moved piece was the king, update its position
        if self.king_piece == start:
            self.king_piece = end
        
        self.last_move = (start, end)
        
        # Check if piece moved into its own trap zone
        player = self.pieces[end]
        if (player == PLAYER_1 and end in self.trap_zone1) or (player == PLAYER_2 and end in self.trap_zone2):
            self.frozen_pieces[end] = 1  # Frozen for 1 turn
        
        # Power Jump rule: 5 consecutive captures without losing own piece
        if (self.consecutive_captures[self.current_player] >= 5 and 
            not self.power_jump_available[self.current_player] and 
            not self.power_jump_used[self.current_player]):
            self.power_jump_available[self.current_player] = True
        
        # Check if we're in a power base - no multi-jump allowed
        in_power_base = (end in POWER_BASE_P1 and self.current_player == PLAYER_1) or (end in POWER_BASE_P2 and self.current_player == PLAYER_2)
        
        # If not a capture move or in power base, switch player
        if not captured or in_power_base:
            self.switch_player()
        elif captured:
            # Check if the same piece can capture again (only for non-king pieces)
            if (end == self.king_piece or 
                self.power_jump_available[self.current_player] or
                (self.last_capturing_piece == end and end not in POWER_BASE_P1 and end not in POWER_BASE_P2)):
                # King piece or power jump or same capturing piece can continue capturing if possible
                king_moves = self.legal_moves(end)
                has_capture = any(self.is_capture_move((end, move)) for move in king_moves)
                if not has_capture:
                    self.switch_player()
            else:
                self.switch_player()
    
    def switch_player(self):
        # Reset captures this turn counter
        self.captures_this_turn[self.current_player] = 0
        self.last_capturing_piece = None
        
        # Reset king piece at end of turn (king power lasts only for one turn)
        if self.current_player == PLAYER_1 and self.king_piece is not None and self.pieces[self.king_piece] == PLAYER_1:
            self.king_piece = None
        elif self.current_player == PLAYER_2 and self.king_piece is not None and self.pieces[self.king_piece] == PLAYER_2:
            self.king_piece = None
        
        # Decrement frozen counters and remove any that have expired
        self.frozen_pieces = {pos: turns-1 for pos, turns in self.frozen_pieces.items() if turns > 1}
        
        self.current_player = 3 - self.current_player
        self.legal_moves_cache.clear()
        
        # Reset consecutive captures if player didn't capture last turn
        if not any(self.is_capture_move(move) for move in self.get_all_valid_moves(self.current_player)):
            self.consecutive_captures[self.current_player] = 0
    
    def is_capture_move(self, move: Tuple[int, int]) -> bool:
        start, end = move
        mx = (self.nodes[start][0] + self.nodes[end][0]) // 2
        my = (self.nodes[start][1] + self.nodes[end][1]) // 2
        if (mx, my) in self.nodes:
            mid = self.nodes.index((mx, my))
            return self.pieces[mid] == 3 - self.current_player
        return False
    
    def use_power_jump(self):
        if self.power_jump_available[self.current_player]:
            self.power_jump_available[self.current_player] = False
            self.power_jump_used[self.current_player] = True
            self.consecutive_captures[self.current_player] = 0  # Reset after using power jump
            return True
        return False
    
    def revive_piece(self, position: int):
        # Only allow revive if player has less than 16 pieces
        if self.score[self.current_player] >= 16:
            return False
            
        if self.capture_counts[self.current_player] < 5:
            return False
            
        if self.pieces[position] != EMPTY:
            return False
            
        self.pieces[position] = self.current_player
        self.score[self.current_player] += 1
        self.capture_counts[self.current_player] -= 5
        return True
    
    def is_game_over(self):
        return self.score[PLAYER_1] == 0 or self.score[PLAYER_2] == 0
    
    def get_all_valid_moves(self, player: int) -> List[Tuple[int, int]]:
        moves = []
        pieces = [i for i, p in enumerate(self.pieces) if p == player and i not in self.frozen_pieces]
        for piece in pieces:
            for move in self.legal_moves(piece):
                moves.append((piece, move))
        return moves


class AIPlayer:
    def __init__(self, difficulty="medium"):
        self.difficulty = difficulty
        self.position_weights = self._calculate_position_weights()
    
    def _calculate_position_weights(self):
        """Calculate weights for each position based on centrality and connectivity"""
        weights = {}
        center_x = sum(x for x, y in POSITIONS) / len(POSITIONS)
        center_y = sum(y for x, y in POSITIONS) / len(POSITIONS)
        
        for i, (x, y) in enumerate(POSITIONS):
            # Distance from center (closer is better)
            dist = math.sqrt((x - center_x)**2 + (y - center_y)**2)
            centrality = 1 - (dist / max(math.sqrt((p[0]-center_x)**2 + (p[1]-center_y)**2) for p in POSITIONS))
            
            # Connectivity (more edges is better)
            connectivity = len(EDGES[i]) / max(len(v) for v in EDGES.values())
            
            weights[i] = 0.6 * centrality + 0.4 * connectivity
        
        return weights
    
    def get_move(self, game_board: GameBoard) -> Optional[Tuple[int, int]]:
        if self.difficulty == "easy":
            return self.get_random_move(game_board)
        elif self.difficulty == "medium":
            return self.get_medium_move(game_board)
        else:
            return self.get_best_move(game_board, depth=3)
    
    def get_random_move(self, game_board: GameBoard) -> Optional[Tuple[int, int]]:
        pieces = [i for i, p in enumerate(game_board.pieces) if p == PLAYER_2 and i not in game_board.frozen_pieces]
        random.shuffle(pieces)
        for piece in pieces:
            moves = game_board.legal_moves(piece)
            if moves:
                return (piece, random.choice(moves))
        return None
    
    def get_medium_move(self, game_board: GameBoard) -> Optional[Tuple[int, int]]:
        # First look for capturing moves (to become king)
        pieces = [i for i, p in enumerate(game_board.pieces) if p == PLAYER_2 and i not in game_board.frozen_pieces]
        random.shuffle(pieces)
        
        for piece in pieces:
            moves = game_board.legal_moves(piece)
            for move in moves:
                if game_board.is_capture_move((piece, move)):
                    return (piece, move)
        
        # If no captures, make weighted random move
        pieces = [i for i, p in enumerate(game_board.pieces) if p == PLAYER_2 and i not in game_board.frozen_pieces]
        if not pieces:
            return None
            
        # Weight pieces by their position quality
        weighted_pieces = []
        for piece in pieces:
            moves = game_board.legal_moves(piece)
            if moves:
                weight = self.position_weights[piece]
                weighted_pieces.extend([piece] * int(weight * 10 + 1))
        
        if not weighted_pieces:
            return None
            
        selected_piece = random.choice(weighted_pieces)
        moves = game_board.legal_moves(selected_piece)
        if not moves:
            return None
            
        # Weight moves by their position quality
        weighted_moves = []
        for move in moves:
            weight = self.position_weights[move]
            weighted_moves.extend([move] * int(weight * 10 + 1))
        
        return (selected_piece, random.choice(weighted_moves))
    
    def get_best_move(self, game_board: GameBoard, depth: int) -> Optional[Tuple[int, int]]:
        def evaluate(gb: GameBoard):
            # Score difference is primary factor
            score_diff = gb.score[PLAYER_2] - gb.score[PLAYER_1]
            
            # Positional advantage
            positional = 0
            for i, player in enumerate(gb.pieces):
                if player == PLAYER_2:
                    positional += self.position_weights[i]
                elif player == PLAYER_1:
                    positional -= self.position_weights[i]
            
            # Mobility - number of available moves
            mobility = 0
            p2_moves = len(gb.get_all_valid_moves(PLAYER_2))
            p1_moves = len(gb.get_all_valid_moves(PLAYER_1))
            mobility = p2_moves - p1_moves
            
            # King advantage
            king = 3 if gb.king_piece is not None and gb.pieces[gb.king_piece] == PLAYER_2 else 0
            
            # Combine factors with weights
            return score_diff * 10 + positional * 2 + mobility * 0.5 + king
        
        # Simple minimax implementation
        def minimax(gb: GameBoard, depth: int, maximizing_player: bool, alpha: float, beta: float):
            if depth == 0 or gb.is_game_over():
                return evaluate(gb), None
            
            if maximizing_player:
                max_eval = -math.inf
                best_move = None
                for move in gb.get_all_valid_moves(PLAYER_2):
                    new_gb = copy.deepcopy(gb)
                    new_gb.make_move(move[0], move[1])
                    eval, _ = minimax(new_gb, depth-1, False, alpha, beta)
                    if eval > max_eval:
                        max_eval = eval
                        best_move = move
                    alpha = max(alpha, eval)
                    if beta <= alpha:
                        break
                return max_eval, best_move
            else:
                min_eval = math.inf
                best_move = None
                for move in gb.get_all_valid_moves(PLAYER_1):
                    new_gb = copy.deepcopy(gb)
                    new_gb.make_move(move[0], move[1])
                    eval, _ = minimax(new_gb, depth-1, True, alpha, beta)
                    if eval < min_eval:
                        min_eval = eval
                        best_move = move
                    beta = min(beta, eval)
                    if beta <= alpha:
                        break
                return min_eval, best_move
        
        _, best_move = minimax(game_board, depth, True, -math.inf, math.inf)
        return best_move


class Bead16Game:
    def __init__(self, root):
        self.root = root
        self.root.title("Bead 16 Strategy Game")
        self.root.geometry("1000x950")  # Adjusted window size
        
        # Initialize components
        self.sound_manager = SoundManager()
        self.game_board = GameBoard()
        self.ai_player = AIPlayer()
        
        # Game state
        self.game_mode = None
        self.ai_difficulty = None
        self.selected = None
        self.game_over = False
        self.animation_in_progress = False
        self.turn_start_time = time.time()
        
        # UI settings
        self.bg_color = "#0a0a1a"  # Dark blue background
        self.button_color = "#4a7a8c"
        self.button_fg = "white"
        self.title_font = ("Arial", 36, "bold")  # Fallback font if Orbitron not available
        self.menu_font = ("Arial", 16)
        self.status_font = ("Arial", 12)
        
        # Animation control
        self.animations_active = False
        self.star_animation_id = None
        self.title_animation_id = None
        
        # Color scheme
        self.board_bg = "#BE9E84"
        self.edge_color = "#442318"
        self.neon_green = "#39FF14"
        self.neon_blue = "#00FFFF"
        self.neon_red = "#FF355E"
        self.last_move_color = "#FFFF00"
        self.trap_zone_color = "#000000"  #color for trap zones
        self.bahubali_zone_color = "#f000ff"  #color for bahubali zone
        self.power_base_color = "#FFFFFF"  #color for power base zones
        
        # Create UI containers
        self.main_frame = tk.Frame(root, bg=self.bg_color)
        self.game_frame = tk.Frame(root)
        self.menu_frame = tk.Frame(root, bg=self.bg_color)
        
        # Start the game
        self.show_home_menu()
        self.sound_manager.play_background_music()
    
    def show_home_menu(self):
        self.clear_window()
        self.animations_active = True
        
        self.main_frame = tk.Frame(self.root, bg=self.bg_color)
        self.main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Create canvas for animated background
        self.home_canvas = tk.Canvas(self.main_frame, bg=self.bg_color, highlightthickness=0)
        self.home_canvas.pack(fill=tk.BOTH, expand=True)
        
        # Create animated stars
        self.stars = []
        for _ in range(50):  # Reduced number of stars for better performance
            x = random.randint(0, 1000)
            y = random.randint(0, 800)
            size = random.randint(1, 3)
            star = self.home_canvas.create_oval(x, y, x+size, y+size, fill="white", outline="")
            self.stars.append(star)
        
        # Start star animation
        self.animate_stars()
        
        # Create glowing title effect
        self.title_label = tk.Label(self.home_canvas, text="BEAD 16", font=self.title_font, 
                                  fg="#00FFFF", bg=self.bg_color)
        self.title_label.place(relx=0.5, rely=0.2, anchor=tk.CENTER)
        
        # Create pulsing effect for title
        self.title_colors = cycle(["#00FFFF", "#00FFAA", "#00FF88", "#00FFAA"])
        self.pulse_title()
        
        # Create subtitle
        subtitle = tk.Label(self.home_canvas, text="STRATEGY GAME", font=("Arial", 18), 
                          fg="#FF355E", bg=self.bg_color)
        subtitle.place(relx=0.5, rely=0.27, anchor=tk.CENTER)
        
        # Create button container with sci-fi panel effect
        button_container = tk.Frame(self.home_canvas, bg="#1a1a2e", bd=2, relief=tk.RIDGE)
        button_container.place(relx=0.5, rely=0.5, anchor=tk.CENTER, width=400, height=350)
        
        # Add panel decoration
        self.home_canvas.create_rectangle(300, 300, 700, 650, outline="#00FFFF", width=2, dash=(5,5))
        
        # Create buttons with gaming style
        button_style = {
            'font': ("Arial", 16),
            'bg': "#16213E",
            'fg': "white",
            'width': 20,
            'height': 2,
            'bd': 0,
            'activebackground': "#0F3460",
            'activeforeground': "white",
            'relief': tk.RAISED,
            'highlightthickness': 0,
            'highlightbackground': "#00FFFF",
            'highlightcolor': "#00FFFF"
        }
        
        # Button hover effects
        def on_enter(e):
            e.widget['bg'] = "#0F3460"
            e.widget['fg'] = "#00FFFF"
            self.sound_manager.play_sound_effect(self.sound_manager.button_sound)
        
        def on_leave(e):
            e.widget['bg'] = "#16213E"
            e.widget['fg'] = "white"
        
        play_btn = tk.Button(button_container, text="PLAY GAME", 
                           command=lambda: [self.sound_manager.play_sound_effect(self.sound_manager.button_sound), 
                                           self.show_play_options()], 
                           **button_style)
        play_btn.pack(pady=10, fill=tk.X)
        play_btn.bind("<Enter>", on_enter)
        play_btn.bind("<Leave>", on_leave)
        
        options_btn = tk.Button(button_container, text="OPTIONS", 
                              command=lambda: [self.sound_manager.play_sound_effect(self.sound_manager.button_sound), 
                                              self.show_options()], 
                              **button_style)
        options_btn.pack(pady=10, fill=tk.X)
        options_btn.bind("<Enter>", on_enter)
        options_btn.bind("<Leave>", on_leave)
        
        quit_btn = tk.Button(button_container, text="QUIT", 
                            command=lambda: [self.sound_manager.play_sound_effect(self.sound_manager.button_sound), 
                                            self.root.quit()], 
                            **button_style)
        quit_btn.pack(pady=10, fill=tk.X)
        quit_btn.bind("<Enter>", on_enter)
        quit_btn.bind("<Leave>", on_leave)
        
        # Footer with version info
        footer = tk.Label(self.home_canvas, text="© 2025 BEAD 16 v2.0", font=("Arial", 10), 
                        fg="#4a7a8c", bg=self.bg_color)
        footer.place(relx=0.5, rely=0.95, anchor=tk.CENTER)
        
        # Add some decorative elements
        self.home_canvas.create_line(100, 150, 300, 150, fill="#00FFFF", width=2)
        self.home_canvas.create_line(700, 150, 900, 150, fill="#00FFFF", width=2)
        
        # Add some futuristic looking lines
        for i in range(5):
            y = 250 + i * 50
            self.home_canvas.create_line(200, y, 800, y, fill="#4a7a8c", width=1, dash=(5,5))
    
    def animate_stars(self):
        if not self.animations_active:
            return
            
        try:
            for star in self.stars:
                # Move stars slightly
                x1, y1, x2, y2 = self.home_canvas.coords(star)
                self.home_canvas.move(star, 0, 1)
                
                # Reset stars that go off screen
                if y1 > 800:
                    self.home_canvas.coords(star, x1, -5, x2, -5 + (y2-y1))
        except tk.TclError:
            # Canvas was destroyed, stop animation
            return
            
        self.star_animation_id = self.root.after(50, self.animate_stars)
    
    def pulse_title(self):
        if not self.animations_active:
            return
            
        try:
            color = next(self.title_colors)
            self.title_label.config(fg=color)
        except tk.TclError:
            # Label was destroyed, stop animation
            return
            
        self.title_animation_id = self.root.after(500, self.pulse_title)
    
    def clear_window(self):
        # Stop any running animations
        self.animations_active = False
        if self.star_animation_id:
            self.root.after_cancel(self.star_animation_id)
        if self.title_animation_id:
            self.root.after_cancel(self.title_animation_id)
        
        # Destroy all widgets
        for widget in self.root.winfo_children():
            widget.destroy()
    
    def show_play_options(self):
        self.clear_window()
        self.animations_active = True
        
        self.menu_frame = tk.Frame(self.root, bg=self.bg_color)
        self.menu_frame.pack(fill=tk.BOTH, expand=True)
        
        # Create canvas for animated background
        canvas = tk.Canvas(self.menu_frame, bg=self.bg_color, highlightthickness=0)
        canvas.pack(fill=tk.BOTH, expand=True)
        
        # Title
        title_label = tk.Label(canvas, text="SELECT GAME MODE", font=self.title_font, 
                             fg="#00FFFF", bg=self.bg_color)
        title_label.place(relx=0.5, rely=0.15, anchor=tk.CENTER)
        
        # Button container with sci-fi panel
        button_container = tk.Frame(canvas, bg="#1a1a2e", bd=2, relief=tk.RIDGE)
        button_container.place(relx=0.5, rely=0.5, anchor=tk.CENTER, width=400, height=300)
        
        # Button style
        button_style = {
            'font': ("Arial", 14),
            'bg': "#16213E",
            'fg': "white",
            'width': 25,
            'height': 2,
            'bd': 0,
            'activebackground': "#0F3460",
            'activeforeground': "#00FFFF",
            'relief': tk.RAISED
        }
        
        # Button hover effects
        def on_enter(e):
            e.widget['bg'] = "#0F3460"
            e.widget['fg'] = "#00FFFF"
            self.sound_manager.play_sound_effect(self.sound_manager.button_sound)
        
        def on_leave(e):
            e.widget['bg'] = "#16213E"
            e.widget['fg'] = "white"
        
        ai_btn = tk.Button(button_container, text="PLAY WITH AI", 
                          command=lambda: [self.sound_manager.play_sound_effect(self.sound_manager.button_sound), 
                                          self.show_ai_difficulty()], 
                          **button_style)
        ai_btn.pack(pady=15, fill=tk.X)
        ai_btn.bind("<Enter>", on_enter)
        ai_btn.bind("<Leave>", on_leave)
        
        local_btn = tk.Button(button_container, text="LOCAL MULTIPLAYER", 
                            command=lambda: [self.sound_manager.play_sound_effect(self.sound_manager.button_sound), 
                                            self.start_game("human_vs_human")], 
                            **button_style)
        local_btn.pack(pady=15, fill=tk.X)
        local_btn.bind("<Enter>", on_enter)
        local_btn.bind("<Leave>", on_leave)
        
        back_btn = tk.Button(button_container, text="BACK", 
                           command=lambda: [self.sound_manager.play_sound_effect(self.sound_manager.button_sound), 
                                           self.show_home_menu()], 
                           font=("Arial", 12), bg="#e74c3c", fg="white", width=15, bd=0)
        back_btn.pack(pady=20, fill=tk.X)
        back_btn.bind("<Enter>", lambda e: back_btn.config(bg="#c0392b"))
        back_btn.bind("<Leave>", lambda e: back_btn.config(bg="#e74c3c"))
        
        # Decorative elements
        canvas.create_line(200, 200, 400, 200, fill="#00FFFF", width=2)
        canvas.create_line(600, 200, 800, 200, fill="#00FFFF", width=2)
    
    def show_ai_difficulty(self):
        self.clear_window()
        self.animations_active = True
        
        self.difficulty_frame = tk.Frame(self.root, bg=self.bg_color)
        self.difficulty_frame.pack(fill=tk.BOTH, expand=True)
        
        # Create canvas for animated background
        canvas = tk.Canvas(self.difficulty_frame, bg=self.bg_color, highlightthickness=0)
        canvas.pack(fill=tk.BOTH, expand=True)
        
        title_label = tk.Label(canvas, text="SELECT AI DIFFICULTY", font=self.title_font, 
                             fg="#00FFFF", bg=self.bg_color)
        title_label.place(relx=0.5, rely=0.15, anchor=tk.CENTER)
        
        # Button container with sci-fi panel
        button_container = tk.Frame(canvas, bg="#1a1a2e", bd=2, relief=tk.RIDGE)
        button_container.place(relx=0.5, rely=0.5, anchor=tk.CENTER, width=400, height=300)
        
        # Button style
        button_style = {
            'font': ("Arial", 14),
            'bg': "#16213E",
            'fg': "white",
            'width': 20,
            'height': 2,
            'bd': 0,
            'activebackground': "#0F3460",
            'activeforeground': "#00FFFF",
            'relief': tk.RAISED
        }
        
        # Button hover effects
        def on_enter(e):
            e.widget['bg'] = "#0F3460"
            e.widget['fg'] = "#00FFFF"
            self.sound_manager.play_sound_effect(self.sound_manager.button_sound)
        
        def on_leave(e):
            e.widget['bg'] = "#16213E"
            e.widget['fg'] = "white"
        
        easy_btn = tk.Button(button_container, text="EASY", 
                            command=lambda: [self.sound_manager.play_sound_effect(self.sound_manager.button_sound), 
                                            self.start_game("human_vs_ai", "easy")], 
                            **button_style)
        easy_btn.pack(pady=10, fill=tk.X)
        easy_btn.bind("<Enter>", on_enter)
        easy_btn.bind("<Leave>", on_leave)
        
        medium_btn = tk.Button(button_container, text="MEDIUM", 
                              command=lambda: [self.sound_manager.play_sound_effect(self.sound_manager.button_sound), 
                                              self.start_game("human_vs_ai", "medium")], 
                              **button_style)
        medium_btn.pack(pady=10, fill=tk.X)
        medium_btn.bind("<Enter>", on_enter)
        medium_btn.bind("<Leave>", on_leave)
        
        hard_btn = tk.Button(button_container, text="HARD", 
                            command=lambda: [self.sound_manager.play_sound_effect(self.sound_manager.button_sound), 
                                            self.start_game("human_vs_ai", "hard")], 
                            **button_style)
        hard_btn.pack(pady=10, fill=tk.X)
        hard_btn.bind("<Enter>", on_enter)
        hard_btn.bind("<Leave>", on_leave)
        
        back_btn = tk.Button(button_container, text="BACK", 
                            command=lambda: [self.sound_manager.play_sound_effect(self.sound_manager.button_sound), 
                                            self.show_play_options()], 
                            font=("Arial", 12), bg="#e74c3c", fg="white", width=15, bd=0)
        back_btn.pack(pady=20, fill=tk.X)
        back_btn.bind("<Enter>", lambda e: back_btn.config(bg="#c0392b"))
        back_btn.bind("<Leave>", lambda e: back_btn.config(bg="#e74c3c"))
        
        # Decorative elements
        canvas.create_line(200, 200, 400, 200, fill="#00FFFF", width=2)
        canvas.create_line(600, 200, 800, 200, fill="#00FFFF", width=2)
    
    def show_options(self):
        self.clear_window()
        self.animations_active = True
        
        options_frame = tk.Frame(self.root, bg=self.bg_color)
        options_frame.pack(fill=tk.BOTH, expand=True)
        
        # Create canvas for animated background
        canvas = tk.Canvas(options_frame, bg=self.bg_color, highlightthickness=0)
        canvas.pack(fill=tk.BOTH, expand=True)
        
        title_label = tk.Label(canvas, text="OPTIONS", font=self.title_font, 
                             fg="#00FFFF", bg=self.bg_color)
        title_label.place(relx=0.5, rely=0.15, anchor=tk.CENTER)
        
        # Options container with sci-fi panel
        options_container = tk.Frame(canvas, bg="#1a1a2e", bd=2, relief=tk.RIDGE)
        options_container.place(relx=0.5, rely=0.5, anchor=tk.CENTER, width=500, height=400)
        
        # Music settings
        music_frame = tk.Frame(options_container, bg="#1a1a2e")
        music_frame.pack(pady=15, fill=tk.X)
        
        music_label = tk.Label(music_frame, text="MUSIC VOLUME:", font=("Arial", 14), 
                             fg="white", bg="#1a1a2e")
        music_label.pack(side=tk.LEFT, padx=10)
        
        self.music_volume = tk.DoubleVar(value=self.sound_manager.music_volume)
        music_slider = tk.Scale(music_frame, from_=0, to=1, resolution=0.1, orient=tk.HORIZONTAL,
                               variable=self.music_volume, command=self.update_music_volume,
                               bg="#1a1a2e", fg="white", highlightthickness=0, 
                               troughcolor="#16213E", activebackground="#00FFFF",
                               sliderrelief=tk.RAISED)
        music_slider.pack(side=tk.LEFT, fill=tk.X, expand=True)
        
        # Sound effects settings
        sound_frame = tk.Frame(options_container, bg="#1a1a2e")
        sound_frame.pack(pady=15, fill=tk.X)
        
        sound_label = tk.Label(sound_frame, text="SOUND VOLUME:", font=("Arial", 14), 
                             fg="white", bg="#1a1a2e")
        sound_label.pack(side=tk.LEFT, padx=10)
        
        self.sound_volume = tk.DoubleVar(value=self.sound_manager.sound_volume)
        sound_slider = tk.Scale(sound_frame, from_=0, to=1, resolution=0.1, orient=tk.HORIZONTAL,
                               variable=self.sound_volume, command=self.update_sound_volume,
                               bg="#1a1a2e", fg="white", highlightthickness=0,
                               troughcolor="#16213E", activebackground="#00FFFF",
                               sliderrelief=tk.RAISED)
        sound_slider.pack(side=tk.LEFT, fill=tk.X, expand=True)
        
        # Toggle buttons
        toggle_frame = tk.Frame(options_container, bg="#1a1a2e")
        toggle_frame.pack(pady=20)
        
        self.music_var = tk.BooleanVar(value=self.sound_manager.music_enabled)
        music_toggle = tk.Checkbutton(toggle_frame, text="MUSIC", variable=self.music_var,
                                     command=self.toggle_music, font=("Arial", 14), 
                                     bg="#1a1a2e", fg="white", selectcolor="#00FFFF",
                                     activebackground="#1a1a2e", activeforeground="white")
        music_toggle.pack(side=tk.LEFT, padx=20)
        
        self.sound_var = tk.BooleanVar(value=self.sound_manager.sound_effects_enabled)
        sound_toggle = tk.Checkbutton(toggle_frame, text="SOUND EFFECTS", variable=self.sound_var,
                                     command=self.toggle_sound_effects, font=("Arial", 14),
                                     bg="#1a1a2e", fg="white", selectcolor="#00FFFF",
                                     activebackground="#1a1a2e", activeforeground="white")
        sound_toggle.pack(side=tk.LEFT, padx=20)
        
        back_btn = tk.Button(options_container, text="BACK", 
                            command=lambda: [self.sound_manager.play_sound_effect(self.sound_manager.button_sound), 
                                            self.show_home_menu()], 
                            font=("Arial", 12), bg="#e74c3c", fg="white", width=15, bd=0)
        back_btn.pack(pady=30)
        back_btn.bind("<Enter>", lambda e: back_btn.config(bg="#c0392b"))
        back_btn.bind("<Leave>", lambda e: back_btn.config(bg="#e74c3c"))
        
        # Decorative elements
        canvas.create_line(150, 200, 350, 200, fill="#00FFFF", width=2)
        canvas.create_line(650, 200, 850, 200, fill="#00FFFF", width=2)
    
    def update_music_volume(self, volume):
        self.sound_manager.set_music_volume(float(volume))
    
    def update_sound_volume(self, volume):
        self.sound_manager.set_sound_volume(float(volume))
    
    def toggle_music(self):
        self.sound_manager.music_enabled = self.music_var.get()
        if self.sound_manager.music_enabled:
            self.sound_manager.play_background_music()
        else:
            mixer.music.stop()
    
    def toggle_sound_effects(self):
        self.sound_manager.sound_effects_enabled = self.sound_var.get()
    
    def start_game(self, game_mode, ai_difficulty=None):
        self.game_mode = game_mode
        self.ai_difficulty = ai_difficulty
        self.ai_player.difficulty = ai_difficulty
        
        self.clear_window()
        
        # Show toss screen before starting the game
        self.show_toss_screen()
    
    def show_toss_screen(self):
        self.clear_window()
        self.animations_active = True
        
        toss_frame = tk.Frame(self.root, bg=self.bg_color)
        toss_frame.pack(fill=tk.BOTH, expand=True)
        
        # Create canvas for animated background
        canvas = tk.Canvas(toss_frame, bg=self.bg_color, highlightthickness=0)
        canvas.pack(fill=tk.BOTH, expand=True)
        
        title_label = tk.Label(canvas, text="COIN TOSS", font=self.title_font, 
                             fg="#00FFFF", bg=self.bg_color)
        title_label.place(relx=0.5, rely=0.15, anchor=tk.CENTER)
        
        # Create coin images (simplified version without text)
        self.coin_images = [
            self.create_simple_coin("gold"),  # Heads
            self.create_simple_coin("silver")  # Tails
        ]
        
        # Create spinning animation frames
        self.coin_animation_frames = []
        for i in range(8):
            color = "gold" if i % 2 == 0 else "silver"
            self.coin_animation_frames.append(self.create_simple_coin(color))
        
        self.coin_label = tk.Label(canvas, image=self.coin_images[0], bg=self.bg_color)
        self.coin_label.place(relx=0.5, rely=0.4, anchor=tk.CENTER)
        
        # Player choice buttons
        choice_frame = tk.Frame(canvas, bg=self.bg_color)
        choice_frame.place(relx=0.5, rely=0.6, anchor=tk.CENTER)
        
        button_style = {
            'font': ("Arial", 14),
            'bg': "#16213E",
            'fg': "white",
            'width': 8,
            'height': 2,
            'bd': 0,
            'activebackground': "#0F3460",
            'activeforeground': "#00FFFF",
            'relief': tk.RAISED
        }
        
        heads_btn = tk.Button(choice_frame, text="HEADS", 
                             command=lambda: self.start_toss(0),
                             **button_style)
        heads_btn.pack(side=tk.LEFT, padx=10)
        heads_btn.bind("<Enter>", lambda e: heads_btn.config(bg="#0F3460", fg="#00FFFF"))
        heads_btn.bind("<Leave>", lambda e: heads_btn.config(bg="#16213E", fg="white"))
        
        tails_btn = tk.Button(choice_frame, text="TAILS", 
                             command=lambda: self.start_toss(1),
                             **button_style)
        tails_btn.pack(side=tk.LEFT, padx=10)
        tails_btn.bind("<Enter>", lambda e: tails_btn.config(bg="#0F3460", fg="#00FFFF"))
        tails_btn.bind("<Leave>", lambda e: tails_btn.config(bg="#16213E", fg="white"))
        
        # Instruction label
        instruct_label = tk.Label(canvas, text="Player 1: Choose heads or tails", 
                                font=("Arial", 12), fg="white", bg=self.bg_color)
        instruct_label.place(relx=0.5, rely=0.7, anchor=tk.CENTER)
        
        # Decorative elements
        canvas.create_line(200, 300, 400, 300, fill="#00FFFF", width=2)
        canvas.create_line(600, 300, 800, 300, fill="#00FFFF", width=2)

    def create_simple_coin(self, color):
        """Create a simple coin image without text"""
        img = tk.PhotoImage(width=150, height=150)
        
        # Draw a simple circle
        for x in range(150):
            for y in range(150):
                if (x-75)**2 + (y-75)**2 <= 75**2:
                    img.put(color, (x, y))
        
        return img

    def start_toss(self, player_choice):
        # Disable buttons during animation
        for widget in self.root.winfo_children():
            if isinstance(widget, tk.Button):
                widget.config(state=tk.DISABLED)
        
        self.player_choice = player_choice  # 0 for heads, 1 for tails
        self.toss_result = random.randint(0, 1)
        self.spin_count = 0
        self.animate_coin_spin()

    def animate_coin_spin(self):
        if self.spin_count < 15:  # Spin for 15 frames
            frame_idx = self.spin_count % len(self.coin_animation_frames)
            self.coin_label.config(image=self.coin_animation_frames[frame_idx])
            self.spin_count += 1
            self.root.after(100, self.animate_coin_spin)
        else:
            # Show final result
            self.coin_label.config(image=self.coin_images[self.toss_result])
            self.root.after(1000, self.show_toss_result)

    def show_toss_result(self):
        # Re-enable buttons
        for widget in self.root.winfo_children():
            if isinstance(widget, tk.Button):
                widget.config(state=tk.NORMAL)
        
        # Determine winner
        if self.player_choice == self.toss_result:
            winner = PLAYER_1
            message = "Player 1 wins the toss and goes first!"
        else:
            winner = PLAYER_2
            message = "Player 2 wins the toss and goes first!"
        
        # Set the current player to the toss winner
        self.game_board.current_player = winner
        
        # Show result popup
        result_window = tk.Toplevel(self.root)
        result_window.title("Toss Result")
        result_window.geometry("400x200")
        result_window.configure(bg=self.bg_color)
        result_window.resizable(False, False)
        
        # Center the window
        x = self.root.winfo_x() + (self.root.winfo_width() // 2) - 200
        y = self.root.winfo_y() + (self.root.winfo_height() // 2) - 100
        result_window.geometry(f"+{x}+{y}")
        
        # Result label
        result_label = tk.Label(result_window, text=message, font=("Arial", 16), 
                              fg="#00FFFF", bg=self.bg_color)
        result_label.pack(pady=20)
        
        # Continue button
        continue_btn = tk.Button(result_window, text="Continue", 
                               command=lambda: [result_window.destroy(), 
                                               self.initialize_game_after_toss(winner)],
                               font=("Arial", 12), bg="#16213E", fg="white", 
                               width=10, bd=0)
        continue_btn.pack(pady=20)
        continue_btn.bind("<Enter>", lambda e: continue_btn.config(bg="#0F3460", fg="#00FFFF"))
        continue_btn.bind("<Leave>", lambda e: continue_btn.config(bg="#16213E", fg="white"))
        
        # Make window modal
        result_window.grab_set()
        result_window.focus_force()
    
    def initialize_game_after_toss(self, starting_player):
        self.clear_window()
        
        # Main game container
        self.game_frame = tk.Frame(self.root)
        self.game_frame.pack(fill=tk.BOTH, expand=True)
        
        # Create control panel with sci-fi look
        self.control_frame = tk.Frame(self.game_frame, bg="#16213E", padx=10, pady=10)
        self.control_frame.pack(fill=tk.X)
        
        # Status labels with gaming font
        self.status_label = tk.Label(self.control_frame, text="", font=("Arial", 12, "bold"), 
                                   fg="#00FFFF", bg="#16213E")
        self.status_label.pack(side=tk.LEFT, padx=10)
        
        self.score_label = tk.Label(self.control_frame, text="", font=("Arial", 12, "bold"), 
                                  fg="white", bg="#16213E")
        self.score_label.pack(side=tk.LEFT, padx=20)
        
        self.timer_label = tk.Label(self.control_frame, text="", font=("Arial", 12, "bold"), 
                                  fg="white", bg="#16213E")
        self.timer_label.pack(side=tk.RIGHT, padx=10)
        
        button_frame = tk.Frame(self.control_frame, bg="#16213E")
        button_frame.pack(side=tk.RIGHT)
        
        # Game control buttons
        self.home_btn = tk.Button(button_frame, text="HOME", 
                                command=lambda: [self.sound_manager.play_sound_effect(self.sound_manager.button_sound), 
                                                self.show_home_menu()], 
                                font=("Arial", 10), bg="#e74c3c", fg="white", width=8, bd=0)
        self.home_btn.pack(side=tk.LEFT, padx=5)
        self.home_btn.bind("<Enter>", lambda e: self.home_btn.config(bg="#c0392b"))
        self.home_btn.bind("<Leave>", lambda e: self.home_btn.config(bg="#e74c3c"))
        
        # Create a container frame for the canvas to help with centering
        canvas_container = tk.Frame(self.game_frame)
        canvas_container.pack(expand=True, fill=tk.BOTH)
        
        # Create game canvas with some padding
        self.canvas = tk.Canvas(canvas_container, width=800, height=800, bg=self.board_bg, highlightthickness=0)
        self.canvas.pack(pady=20)
        
        # Initialize game with the correct starting player
        self.reset_game()
        self.game_board.current_player = starting_player
        self.canvas.bind("<Button-1>", self.on_click)
        self.draw_board()
        self.update_status()
        self.root.after(1000, self.check_timer)
        
        # If playing against AI and AI goes first
        if self.game_mode == "human_vs_ai" and self.game_board.current_player == PLAYER_2:
            self.root.after(500, self.ai_move)
    
    def reset_game(self):
        self.game_board.reset()
        self.selected = None
        self.game_over = False
        self.animation_in_progress = False
        self.turn_start_time = time.time()
    
    def draw_board(self):
        self.canvas.delete("all")
        
        # Draw edges
        for i, (x, y) in enumerate(self.game_board.nodes):
            for j in self.game_board.edges.get(i, []):
                x2, y2 = self.game_board.nodes[j]
                self.canvas.create_line(x, y, x2, y2, fill=self.edge_color, width=3)
        
        # Draw trap zones with orange borders
        for i in self.game_board.trap_zone1:  # Player 1's trap zone
            x, y = self.game_board.nodes[i]
            self.canvas.create_oval(x-22, y-22, x+22, y+22, outline=self.trap_zone_color, width=2, dash=(3,3))
        
        for i in self.game_board.trap_zone2:  # Player 2's trap zone
            x, y = self.game_board.nodes[i]
            self.canvas.create_oval(x-22, y-22, x+22, y+22, outline=self.trap_zone_color, width=2, dash=(3,3))
        
        # Draw Bahubali zones
        for i in self.game_board.bahubali_zone:
            x, y = self.game_board.nodes[i]
            self.canvas.create_oval(x-22, y-22, x+22, y+22, outline=self.bahubali_zone_color, width=2, dash=(3,3))
        
        # Draw power base zones
        for i in POWER_BASE_P1:
            x, y = self.game_board.nodes[i]
            self.canvas.create_oval(x-22, y-22, x+22, y+22, outline=self.power_base_color, width=2, dash=(3,3))
        
        for i in POWER_BASE_P2:
            x, y = self.game_board.nodes[i]
            self.canvas.create_oval(x-22, y-22, x+22, y+22, outline=self.power_base_color, width=2, dash=(3,3))
        
        # Draw pieces
        for i, (x, y) in enumerate(self.game_board.nodes):
            color = self.board_bg
            outline = self.edge_color
            if self.game_board.pieces[i] == PLAYER_1:
                color = self.neon_blue
                outline = "#0096FF"
            elif self.game_board.pieces[i] == PLAYER_2:
                color = self.neon_red
                outline = "#CC0000"
            
            self.canvas.create_oval(x-20, y-20, x+20, y+20, fill=color, outline=outline, width=3)
            
            # Draw crown for king piece
            if i == self.game_board.king_piece:
                self.canvas.create_text(x, y-5, text="♛", font=("Arial", 16), fill="gold")
            
            # Draw snowflake for frozen pieces
            if i in self.game_board.frozen_pieces:
                self.canvas.create_text(x, y+15, text="❄", font=("Arial", 12), fill="white")
        
        # Highlight last move
        if self.game_board.last_move:
            start, end = self.game_board.last_move
            x1, y1 = self.game_board.nodes[start]
            x2, y2 = self.game_board.nodes[end]
            self.canvas.create_line(x1, y1, x2, y2, fill=self.last_move_color, width=2, dash=(3, 3))
        
        # Highlight selected piece and legal moves
        if self.selected is not None:
            x, y = self.game_board.nodes[self.selected]
            self.canvas.create_oval(x-25, y-25, x+25, y+25, outline=self.neon_green, width=4)
            
            for move in self.game_board.legal_moves(self.selected):
                xm, ym = self.game_board.nodes[move]
                self.canvas.create_line(x, y, xm, ym, fill=self.neon_green, width=3, dash=(5, 3))
                self.canvas.create_oval(xm-22, ym-22, xm+22, ym+22, outline=self.neon_green, width=4)
        
        # Draw animating piece if animation is in progress
        if hasattr(self, 'animating_piece') and self.animation_in_progress and self.animating_piece is not None:
            start_x, start_y = self.game_board.nodes[self.animating_from]
            end_x, end_y = self.game_board.nodes[self.animating_to]
            
            progress = self.animation_step / ANIMATION_FRAMES
            current_x = start_x + (end_x - start_x) * progress
            current_y = start_y + (end_y - start_y) * progress
            
            # Use the correct color based on the moving piece
            if self.animating_piece == PLAYER_1:
                color = self.neon_blue
                outline = "#0096FF"
            else:
                color = self.neon_red
                outline = "#CC0000"
            
            self.canvas.create_oval(current_x-20, current_y-20, current_x+20, current_y+20, 
                                  fill=color, outline=outline, width=3)
    
    def animate_move(self, start, end):
        self.animation_in_progress = True
        self.animating_piece = self.game_board.pieces[start]  # Store the actual piece value
        self.animating_from = start
        self.animating_to = end
        self.animation_step = 0
        
        self.sound_manager.play_sound_effect(self.sound_manager.move_sound)
        
        def animation_update():
            if self.animation_step < ANIMATION_FRAMES:
                self.animation_step += 1
                self.draw_board()
                self.root.after(30, animation_update)
            else:
                self.animation_in_progress = False
                del self.animating_piece
                del self.animating_from
                del self.animating_to
                
                # Check if this was a capture move
                mx = (self.game_board.nodes[start][0] + self.game_board.nodes[end][0]) // 2
                my = (self.game_board.nodes[start][1] + self.game_board.nodes[end][1]) // 2
                if (mx, my) in self.game_board.nodes:
                    mid = self.game_board.nodes.index((mx, my))
                    if self.game_board.pieces[mid] == 3 - self.game_board.current_player:
                        self.sound_manager.play_sound_effect(self.sound_manager.capture_sound)
                
                self.game_board.make_move(start, end)
                self.selected = None
                self.turn_start_time = time.time()
                
                if self.game_board.is_game_over():
                    winner = 3 - self.game_board.current_player
                    self.sound_manager.play_sound_effect(self.sound_manager.victory_sound)
                    messagebox.showinfo("Game Over", f"Player {winner} wins!")
                    self.game_over = True
                elif self.game_mode == "human_vs_ai" and self.game_board.current_player == PLAYER_2:
                    self.root.after(500, self.ai_move)
                
                self.draw_board()
                self.update_status()
        
        animation_update()
    
    def on_click(self, event):
        if self.game_over or self.animation_in_progress:
            return
            
        clicked = self.get_node_at(event.x, event.y)
        if clicked is None:
            return
            
        # Check for revive opportunity
        revives_available = self.game_board.capture_counts[self.game_board.current_player] // 5
        if revives_available > 0 and self.game_board.pieces[clicked] == EMPTY and self.game_board.score[self.game_board.current_player] < 16:
            if messagebox.askyesno("Revive Piece", "Do you want to revive a piece here?"):
                if self.game_board.revive_piece(clicked):
                    self.sound_manager.play_sound_effect(self.sound_manager.button_sound)
                    self.draw_board()
                    self.update_status()
                    return
            
        # Check for power jump opportunity
        if self.game_board.power_jump_available[self.game_board.current_player]:
            if messagebox.askyesno("Power Jump", "Use your Power Jump for an extra move?"):
                if self.game_board.use_power_jump():
                    self.draw_board()
                    self.update_status()
                    return
            
        # Normal move selection
        if self.selected is None:
            if (self.game_board.pieces[clicked] == self.game_board.current_player and 
                clicked not in self.game_board.frozen_pieces):
                self.selected = clicked
                self.sound_manager.play_sound_effect(self.sound_manager.button_sound)
        else:
            if clicked == self.selected:
                self.selected = None
                self.sound_manager.play_sound_effect(self.sound_manager.button_sound)
            elif clicked in self.game_board.legal_moves(self.selected):
                self.animate_move(self.selected, clicked)
                
                # After a capture, if the same piece can capture again, keep it selected
                if self.game_board.is_capture_move((self.selected, clicked)):
                    # Check if we're in a power base - no multi-jump allowed
                    in_power_base = (clicked in POWER_BASE_P1 and self.game_board.current_player == PLAYER_1) or (
                                   clicked in POWER_BASE_P2 and self.game_board.current_player == PLAYER_2)
                    
                    # Only keep selection if it's a king piece, power jump, or can capture again and not in power base
                    if (clicked == self.game_board.king_piece or 
                        self.game_board.power_jump_available[self.game_board.current_player] or
                        (self.game_board.last_capturing_piece == clicked and clicked not in POWER_BASE_P1 and clicked not in POWER_BASE_P2)):
                        moves = self.game_board.legal_moves(clicked)
                        has_capture = any(self.game_board.is_capture_move((clicked, move)) for move in moves)
                        if has_capture:
                            self.selected = clicked
                        else:
                            self.selected = None
                    else:
                        self.selected = None
                else:
                    self.selected = None
            else:
                # Invalid move - visual feedback
                x, y = self.game_board.nodes[clicked]
                self.canvas.create_oval(x-22, y-22, x+22, y+22, outline="red", width=3)
                self.canvas.after(300, self.draw_board)
        
        self.draw_board()
        self.update_status()
    
    def get_node_at(self, x, y):
        for i, (nx, ny) in enumerate(self.game_board.nodes):
            if (x - nx)**2 + (y - ny)**2 <= 25**2:
                return i
        return None
    
    def ai_move(self):
        if self.game_over or self.animation_in_progress:
            return
            
        # Check for power jump opportunity
        if self.game_board.power_jump_available[PLAYER_2]:
            self.game_board.use_power_jump()
            
        move = self.ai_player.get_move(self.game_board)
        if move:
            start, end = move
            self.animate_move(start, end)
            
            # Check if AI can revive a piece
            revives_available = self.game_board.capture_counts[PLAYER_2] // 5
            if revives_available > 0 and self.game_board.score[PLAYER_2] < 16:
                # Find best position to revive
                empty_positions = [i for i, p in enumerate(self.game_board.pieces) if p == EMPTY]
                if empty_positions:
                    # Choose position closest to opponent's pieces
                    best_pos = max(empty_positions, 
                                 key=lambda pos: min(
                                     abs(self.game_board.nodes[pos][0] - self.game_board.nodes[opp][0]) + 
                                     abs(self.game_board.nodes[pos][1] - self.game_board.nodes[opp][1])
                                     for opp in [i for i, p in enumerate(self.game_board.pieces) if p == PLAYER_1]
                                 ))
                    self.game_board.revive_piece(best_pos)
                    self.draw_board()
                    self.update_status()
    
    def update_status(self):
        player_text = {PLAYER_1: "PLAYER 1 (BLUE)", PLAYER_2: "PLAYER 2 (RED)"}
        
        if self.game_mode == "human_vs_ai":
            player_text[PLAYER_2] = f"AI (RED - {self.ai_difficulty.upper()})"
        
        status_text = f"CURRENT TURN: {player_text[self.game_board.current_player]}"
        
        # Add king piece indicator
        if self.game_board.king_piece is not None and self.game_board.pieces[self.game_board.king_piece] == self.game_board.current_player:
            status_text += " | KING ACTIVE"
        
        # Add revive counter
        revives_available = self.game_board.capture_counts[self.game_board.current_player] // 5
        if revives_available > 0 and self.game_board.score[self.game_board.current_player] < 16:
            status_text += f" | REVIVES: {revives_available}"
            
        # Add power jump indicator
        if self.game_board.power_jump_available[self.game_board.current_player]:
            status_text += " | POWER JUMP AVAILABLE"
        
        self.status_label.config(text=status_text)
        
        # Color the score based on who's winning
        blue_score = self.game_board.score[PLAYER_1]
        red_score = self.game_board.score[PLAYER_2]
        
        if blue_score > red_score:
            score_text = f"BLUE: {blue_score} (▲)  RED: {red_score}"
        elif red_score > blue_score:
            score_text = f"BLUE: {blue_score}  RED: {red_score} (▲)"
        else:
            score_text = f"BLUE: {blue_score}  RED: {red_score} (TIE)"
            
        self.score_label.config(text=score_text)
        
        elapsed = int(time.time() - self.turn_start_time)
        remaining = max(0, TIME_LIMIT - elapsed)
        
        # Change color based on remaining time
        if remaining < 10:
            self.timer_label.config(fg="#e74c3c")
        elif remaining < 20:
            self.timer_label.config(fg="#f39c12")
        else:
            self.timer_label.config(fg="white")
            
        self.timer_label.config(text=f"TIME LEFT: {remaining}s")
    
    def check_timer(self):
        if not self.game_over and not self.animation_in_progress:
            # Don't count down during AI turns
            if not (self.game_mode == "human_vs_ai" and self.game_board.current_player == PLAYER_2):
                elapsed = int(time.time() - self.turn_start_time)
                if elapsed >= TIME_LIMIT:
                    messagebox.showinfo("Time Out", f"Player {self.game_board.current_player} took too long! Turn passed.")
                    self.game_board.switch_player()
                    self.turn_start_time = time.time()
                    self.draw_board()
                    self.update_status()
                    
                    if self.game_mode == "human_vs_ai" and self.game_board.current_player == PLAYER_2:
                        self.root.after(500, self.ai_move)
        
        self.root.after(1000, self.check_timer)


if __name__ == '__main__':
    root = tk.Tk()
    # Set window icon
    try:
        root.iconbitmap(resource_path('icon.ico'))  # You can provide your own icon file
    except:
        pass
    game = Bead16Game(root)
    root.mainloop()