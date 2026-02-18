import arcade
import math
import os

SCREEN_WIDTH = 1216
SCREEN_HEIGHT = 800
SCREEN_TITLE = "Зеркало - Подземелье"

TILE_SIZE = 64
ROOM_WIDTH = 10
ROOM_HEIGHT = 10
UI_HEIGHT = 56
GAP = -64

PLAYER_SPEED = 5

MENU = 0
PLAYING = 1
LEVEL_COMPLETE = 2
GAME_OVER = 3
VICTORY = 4

MENU_MUSIC_PATH = "sounds/lose.mp3"
LEVEL_MUSIC_PATH = "sounds/underground.mp3"
GAMEOVER_MUSIC_PATH = "sounds/lose.mp3"
VICTORY_MUSIC_PATH = "sounds/win.mp3"

class MenuView(arcade.View):
    def __init__(self):
        super().__init__()
        self.menu_music = None
        self.menu_player = None
        if os.path.exists(MENU_MUSIC_PATH):
            self.menu_music = arcade.Sound(MENU_MUSIC_PATH)
        
    def on_show(self):
        arcade.set_background_color(arcade.color.DARK_SLATE_GRAY)
        if self.menu_music:
            self.menu_player = self.menu_music.play(loop=True)
        
    def on_hide(self):
        if self.menu_music and self.menu_player is not None:
            self.menu_music.stop(self.menu_player)
            self.menu_player = None
        
    def on_draw(self):
        self.clear()
        
        arcade.draw_text(
            "ЗЕРКАЛО", 
            SCREEN_WIDTH // 2, 
            SCREEN_HEIGHT - 150,
            arcade.color.GOLD,
            64,
            anchor_x="center"
        )
        
        arcade.draw_text(
            "Подземелье", 
            SCREEN_WIDTH // 2, 
            SCREEN_HEIGHT - 220,
            arcade.color.LIGHT_GRAY,
            32,
            anchor_x="center"
        )
        
        arcade.draw_lrbt_rectangle_filled(
            SCREEN_WIDTH // 2 - 150,
            SCREEN_WIDTH // 2 + 150,
            SCREEN_HEIGHT // 2 - 30,
            SCREEN_HEIGHT // 2 + 30,
            arcade.color.DARK_BLUE
        )
        
        arcade.draw_text(
            "Начать игру", 
            SCREEN_WIDTH // 2, 
            SCREEN_HEIGHT // 2,
            arcade.color.WHITE,
            28,
            anchor_x="center",
            anchor_y="center"
        )
        
        arcade.draw_lrbt_rectangle_filled(
            SCREEN_WIDTH // 2 - 150,
            SCREEN_WIDTH // 2 + 150,
            SCREEN_HEIGHT // 2 - 130,
            SCREEN_HEIGHT // 2 - 70,
            arcade.color.DARK_RED
        )
        
        arcade.draw_text(
            "Выход", 
            SCREEN_WIDTH // 2, 
            SCREEN_HEIGHT // 2 - 100,
            arcade.color.WHITE,
            28,
            anchor_x="center",
            anchor_y="center"
        )
        
        arcade.draw_text(
            "Управление: WASD для движения, R - перезапуск уровня",
            SCREEN_WIDTH // 2,
            100,
            arcade.color.LIGHT_GRAY,
            20,
            anchor_x="center"
        )
        
    def on_mouse_press(self, x, y, button, modifiers):
        if (SCREEN_WIDTH // 2 - 150 < x < SCREEN_WIDTH // 2 + 150 and
            SCREEN_HEIGHT // 2 - 30 < y < SCREEN_HEIGHT // 2 + 30):
            game_view = GameView()
            self.window.show_view(game_view)
            
        if (SCREEN_WIDTH // 2 - 150 < x < SCREEN_WIDTH // 2 + 150 and
            SCREEN_HEIGHT // 2 - 130 < y < SCREEN_HEIGHT // 2 - 70):
            arcade.close_window()

class Tile(arcade.Sprite):
    def __init__(self, tile_type, x, y):
        super().__init__()
        self.tile_type = tile_type
        self.center_x = x
        self.center_y = y
        
class Wall(Tile):
    def __init__(self, x, y):
        super().__init__("wall", x, y)
        self.texture = arcade.load_texture("sprites/wall.png")
        self.scale = TILE_SIZE / self.texture.width
        self.width = TILE_SIZE
        self.height = TILE_SIZE
        
class Button(Tile):
    def __init__(self, x, y):
        super().__init__("button", x, y)
        self.pressed = False
        
        self.normal_texture = arcade.load_texture("sprites/button_pressed.png")
        self.pressed_texture = arcade.load_texture("sprites/button_unpressed.png")
        
        self.texture = self.normal_texture
        self.scale = TILE_SIZE / self.texture.width * 0.8
        
    def press(self):
        if not self.pressed:
            self.pressed = True
            self.texture = self.pressed_texture
            return True
        return False
        
    def release(self):
        self.pressed = False
        self.texture = self.normal_texture

class Door(Tile):
    def __init__(self, x, y):
        super().__init__("door", x, y)
        self.is_open = False
        
        self.closed_texture = arcade.load_texture("sprites/door_closed.png")
        self.open_texture = arcade.load_texture("sprites/door_open.png")
        
        self.texture = self.closed_texture
        self.scale = TILE_SIZE / self.texture.width * 1.5
        self.width = TILE_SIZE
        self.height = TILE_SIZE * 1.5
        
    def open(self):
        self.is_open = True
        self.texture = self.open_texture
        
    def close(self):
        self.is_open = False
        self.texture = self.closed_texture

class Trap(Tile):
    def __init__(self, x, y, active=True):
        super().__init__("trap", x, y)
        self.active = active
        self.timer = 0
        self.cycle_time = 1.0
        
        self.active_texture = arcade.load_texture("sprites/trap_active.png")
        self.inactive_texture = arcade.load_texture("sprites/trap_inactive.png")
        
        if self.active:
            self.texture = self.active_texture
        else:
            self.texture = self.inactive_texture
            
        self.scale = TILE_SIZE / self.texture.width
        self.width = TILE_SIZE
        self.height = TILE_SIZE
        
    def update_state(self):
        if self.active:
            self.texture = self.active_texture
        else:
            self.texture = self.inactive_texture

class MovingTrap(Trap):
    def __init__(self, x, y, move_offset=(0, 0), move_speed=0):
        super().__init__(x, y, active=True)
        self.timer = None
        self.cycle_time = None
        self.texture = arcade.load_texture("sprites/move_tap.png")
        
        self.start_x = x
        self.start_y = y
        self.offset_x, self.offset_y = move_offset
        self.speed = move_speed
        self.direction = 1
        self.moving = (self.offset_x != 0 or self.offset_y != 0) and self.speed > 0
        
    def update_state(self):
        pass

    def update_position(self, delta_time):
        if not self.moving:
            return
        
        dx_total = self.offset_x
        dy_total = self.offset_y
        distance = math.hypot(dx_total, dy_total)
        if distance == 0:
            return
        
        step = self.speed * delta_time * self.direction
        
        current_dx = self.center_x - self.start_x
        current_dy = self.center_y - self.start_y
        
        norm_x = dx_total / distance
        norm_y = dy_total / distance
        
        new_dx = current_dx + step * norm_x
        new_dy = current_dy + step * norm_y
        
        if self.direction > 0:
            if new_dx * norm_x + new_dy * norm_y >= distance:
                self.center_x = self.start_x + dx_total
                self.center_y = self.start_y + dy_total
                self.direction = -1
            else:
                self.center_x = self.start_x + new_dx
                self.center_y = self.start_y + new_dy
        else:
            if new_dx * norm_x + new_dy * norm_y <= 0:
                self.center_x = self.start_x
                self.center_y = self.start_y
                self.direction = 1
            else:
                self.center_x = self.start_x + new_dx
                self.center_y = self.start_y + new_dy

class Player(arcade.Sprite):
    def __init__(self, x, y, is_knight=True):
        if is_knight:
            texture_path = "sprites/knight.png"
        else:
            texture_path = "sprites/wizard.png"
        
        texture = arcade.load_texture(texture_path)
        
        super().__init__(texture_path)
        
        self.center_x = x
        self.center_y = y
        self.is_knight = is_knight
        
        self.scale = TILE_SIZE / self.texture.width * 1.5
        self.width = TILE_SIZE * 0.7
        self.height = TILE_SIZE * 0.7
        
        self.change_x = 0
        self.change_y = 0
        
        self.facing_right = True if is_knight else False
        
        self.is_alive = True
        self.entered_door = False
        
    def update(self):
        if self.is_alive and not self.entered_door:
            self.center_x += self.change_x
            self.center_y += self.change_y
            
            if self.change_x > 0:
                self.facing_right = True
            elif self.change_x < 0:
                self.facing_right = False

class GameView(arcade.View):
    def __init__(self):
        super().__init__()
        self.game_state = PLAYING
        self.current_level = 0
        self.time_left = 0
        self.time_limit = 0
        
        self.knight = None
        self.wizard = None
        
        self.keys_pressed = set()
        
        self.all_buttons_pressed = False
        
        self.knight_doors = None
        self.wizard_doors = None
        
        self.level_music = None
        self.gameover_music = None
        self.victory_music = None
        self.current_music_player = None
        
        if os.path.exists(LEVEL_MUSIC_PATH):
            self.level_music = arcade.Sound(LEVEL_MUSIC_PATH)
        if os.path.exists(GAMEOVER_MUSIC_PATH):
            self.gameover_music = arcade.Sound(GAMEOVER_MUSIC_PATH)
        if os.path.exists(VICTORY_MUSIC_PATH):
            self.victory_music = arcade.Sound(VICTORY_MUSIC_PATH)
        
        self.levels = [
            self.create_level_1(),
            self.create_level_2(),
            self.create_level_3(),
            self.create_level_4(),
            self.create_level_5(),
            self.create_level_6(),
            self.create_level_7(),
            self.create_level_8(),
            self.create_level_9(),
            self.create_level_10()
        ]
        
        self.load_level(self.current_level)
        
    def play_music(self, music, loop=True):
        if hasattr(self, '_current_sound') and self._current_sound and self.current_music_player:
            self._current_sound.stop(self.current_music_player)
        
        if music:
            self._current_sound = music
            self.current_music_player = music.play(loop=loop)
        else:
            self._current_sound = None
            self.current_music_player = None
    
    def stop_music(self):
        if hasattr(self, '_current_sound') and self._current_sound and self.current_music_player:
            self._current_sound.stop(self.current_music_player)
            self._current_sound = None
            self.current_music_player = None
        
    def create_level_1(self):
        level = {
            "time_limit": 90,
            "left_room": {
                "walls": [(0, y) for y in range(10)] +
                         [(9, y) for y in range(10)] +
                         [(x, 0) for x in range(10)] +
                         [(x, 9) for x in range(10)],
                "buttons": [(2, 2)],
                "doors": [(8, 4)],
                "traps": [],
                "start_pos": (1, 1)
            },
            "right_room": {
                "walls": [(0, y) for y in range(10)] +
                         [(9, y) for y in range(10)] +
                         [(x, 0) for x in range(10)] +
                         [(x, 9) for x in range(10)],
                "buttons": [(7, 2)],
                "doors": [(1, 4)],
                "traps": [],
                "start_pos": (8, 1)
            }
        }
        return level

    def create_level_2(self):
        level = {
            "time_limit": 75,
            "left_room": {
                "walls": [(0, y) for y in range(10)] +
                         [(9, y) for y in range(10)] +
                         [(x, 0) for x in range(10)] +
                         [(x, 9) for x in range(10)] +
                         [(4, y) for y in range(2, 8)],
                "buttons": [(2, 5)],
                "doors": [(8, 5)],
                "traps": [],
                "start_pos": (1, 5)
            },
            "right_room": {
                "walls": [(0, y) for y in range(10)] +
                         [(9, y) for y in range(10)] +
                         [(x, 0) for x in range(10)] +
                         [(x, 9) for x in range(10)] +
                         [(5, y) for y in range(2, 8)],
                "buttons": [(7, 5)],
                "doors": [(1, 5)],
                "traps": [],
                "start_pos": (8, 5)
            }
        }
        return level

    def create_level_3(self):
        level = {
            "time_limit": 70,
            "left_room": {
                "walls": [(0, y) for y in range(10)] +
                         [(9, y) for y in range(10)] +
                         [(x, 0) for x in range(10)] +
                         [(x, 9) for x in range(10)] +
                         [(x, 4) for x in range(3, 7)],
                "buttons": [(2, 2)],
                "doors": [(8, 7)],
                "traps": [(5, 5)],
                "start_pos": (1, 1)
            },
            "right_room": {
                "walls": [(0, y) for y in range(10)] +
                         [(9, y) for y in range(10)] +
                         [(x, 0) for x in range(10)] +
                         [(x, 9) for x in range(10)] +
                         [(x, 4) for x in range(3, 7)],
                "buttons": [(7, 2)],
                "doors": [(1, 7)],
                "traps": [(4, 5)],
                "start_pos": (8, 1)
            }
        }
        return level

    def create_level_4(self):
        level = {
            "time_limit": 65,
            "left_room": {
                "walls": [(0, y) for y in range(10)] +
                         [(9, y) for y in range(10)] +
                         [(x, 0) for x in range(10)] +
                         [(x, 9) for x in range(10)] +
                         [(x, 3) for x in range(2, 8)] +
                         [(2, y) for y in range(3, 7)] +
                         [(7, y) for y in range(3, 7)],
                "buttons": [(4, 5)],
                "doors": [(8, 7)],
                "traps": [],
                "start_pos": (1, 1)
            },
            "right_room": {
                "walls": [(0, y) for y in range(10)] +
                         [(9, y) for y in range(10)] +
                         [(x, 0) for x in range(10)] +
                         [(x, 9) for x in range(10)] +
                         [(x, 3) for x in range(2, 8)] +
                         [(2, y) for y in range(3, 7)] +
                         [(7, y) for y in range(3, 7)],
                "buttons": [(5, 5)],
                "doors": [(1, 7)],
                "traps": [],
                "start_pos": (8, 1)
            }
        }
        return level

    def create_level_5(self):
        level = {
            "time_limit": 60,
            "left_room": {
                "walls": [(0, y) for y in range(10)] +
                         [(9, y) for y in range(10)] +
                         [(x, 0) for x in range(10)] +
                         [(x, 9) for x in range(10)],
                "buttons": [(2, 2)],
                "doors": [(5, 9)],
                "traps": [],
                "start_pos": (1, 1)
            },
            "right_room": {
                "walls": [(0, y) for y in range(10)] +
                         [(9, y) for y in range(10)] +
                         [(x, 0) for x in range(10)] +
                         [(x, 9) for x in range(10)],
                "buttons": [(7, 2)],
                "doors": [(4, 9)],
                "traps": [],
                "start_pos": (8, 1)
            }
        }
        return level

    def create_level_6(self):
        level = {
            "time_limit": 55,
            "left_room": {
                "walls": [(0, y) for y in range(10)] +
                         [(9, y) for y in range(10)] +
                         [(x, 0) for x in range(10)] +
                         [(x, 9) for x in range(10)] +
                         [(4, y) for y in range(1, 5)],
                "buttons": [(2, 2), (7, 7)],
                "doors": [(8, 5)],
                "traps": [],
                "start_pos": (1, 8)
            },
            "right_room": {
                "walls": [(0, y) for y in range(10)] +
                         [(9, y) for y in range(10)] +
                         [(x, 0) for x in range(10)] +
                         [(x, 9) for x in range(10)] +
                         [(5, y) for y in range(1, 5)],
                "buttons": [(7, 2), (2, 7)],
                "doors": [(1, 5)],
                "traps": [],
                "start_pos": (8, 8)
            }
        }
        return level

    def create_level_7(self):
        level = {
            "time_limit": 50,
            "left_room": {
                "walls": [(0, y) for y in range(10)] +
                         [(9, y) for y in range(10)] +
                         [(x, 0) for x in range(10)] +
                         [(x, 9) for x in range(10)] +
                         [(x, 8) for x in range(1, 8)] +
                         [(7, y) for y in range(2, 8)] +
                         [(x, 2) for x in range(2, 7)] +
                         [(2, y) for y in range(3, 7)],
                "buttons": [(4, 4)],
                "doors": [(8, 8)],
                "traps": [(4, 5), (5, 4)],
                "start_pos": (1, 1)
            },
            "right_room": {
                "walls": [(0, y) for y in range(10)] +
                         [(9, y) for y in range(10)] +
                         [(x, 0) for x in range(10)] +
                         [(x, 9) for x in range(10)] +
                         [(x, 8) for x in range(2, 9)] +
                         [(2, y) for y in range(2, 8)] +
                         [(x, 2) for x in range(3, 8)] +
                         [(7, y) for y in range(3, 7)],
                "buttons": [(5, 5)],
                "doors": [(1, 8)],
                "traps": [(5, 4), (4, 5)],
                "start_pos": (8, 1)
            }
        }
        return level

    def create_level_8(self):
        level = {
            "time_limit": 45,
            "left_room": {
                "walls": [(0, y) for y in range(10)] +
                         [(9, y) for y in range(10)] +
                         [(x, 0) for x in range(10)] +
                         [(x, 9) for x in range(10)] +
                         [(3, y) for y in range(1, 4)] +
                         [(6, y) for y in range(5, 8)],
                "buttons": [(2, 6), (7, 1)],
                "doors": [(8, 5)],
                "traps": [(4, 3), (5, 6)],
                "start_pos": (1, 1)
            },
            "right_room": {
                "walls": [(0, y) for y in range(10)] +
                         [(9, y) for y in range(10)] +
                         [(x, 0) for x in range(10)] +
                         [(x, 9) for x in range(10)] +
                         [(6, y) for y in range(1, 4)] +
                         [(3, y) for y in range(5, 8)],
                "buttons": [(7, 6), (2, 1)],
                "doors": [(1, 5)],
                "traps": [(5, 3), (4, 6)],
                "start_pos": (8, 1)
            }
        }
        return level

    def create_level_9(self):
        level = {
            "time_limit": 45,
            "left_room": {
                "walls": [(0, y) for y in range(10)] +
                         [(9, y) for y in range(10)] +
                         [(x, 0) for x in range(10)] +
                         [(x, 9) for x in range(10)] +
                         [(x, 4) for x in range(2, 8)] +
                         [(4, y) for y in range(2, 8)],
                "buttons": [(1, 1), (8, 8)],
                "doors": [(8, 4)],
                "traps": [(4, 2), (4, 6)],
                "start_pos": (1, 8)
            },
            "right_room": {
                "walls": [(0, y) for y in range(10)] +
                         [(9, y) for y in range(10)] +
                         [(x, 0) for x in range(10)] +
                         [(x, 9) for x in range(10)] +
                         [(x, 4) for x in range(2, 8)] +
                         [(5, y) for y in range(2, 8)],
                "buttons": [(8, 1), (1, 8)],
                "doors": [(1, 4)],
                "traps": [(5, 2), (5, 6)],
                "start_pos": (8, 8)
            }
        }
        return level

    def create_level_10(self):
        level = {
            "time_limit": 40,
            "left_room": {
                "walls": [(0, y) for y in range(10)] +
                         [(9, y) for y in range(10)] +
                         [(x, 0) for x in range(10)] +
                         [(x, 9) for x in range(10)] +
                         [(x, 3) for x in range(2, 8)] +
                         [(4, y) for y in range(5, 8)],
                "buttons": [(1, 6), (8, 2)],
                "doors": [(8, 5)],
                "traps": [
                    {"x": 2, "y": 2, "move_x": TILE_SIZE, "move_y": 0, "speed": 60},
                    {"x": 7, "y": 4, "move_x": 0, "move_y": TILE_SIZE, "speed": 60}
                ],
                "start_pos": (1, 1)
            },
            "right_room": {
                "walls": [(0, y) for y in range(10)] +
                         [(9, y) for y in range(10)] +
                         [(x, 0) for x in range(10)] +
                         [(x, 9) for x in range(10)] +
                         [(x, 3) for x in range(2, 8)] +
                         [(5, y) for y in range(5, 8)],
                "buttons": [(8, 6), (1, 2)],
                "doors": [(1, 5)],
                "traps": [
                    {"x": 7, "y": 2, "move_x": -TILE_SIZE, "move_y": 0, "speed": 60},
                    {"x": 2, "y": 4, "move_x": 0, "move_y": -TILE_SIZE, "speed": 60}
                ],
                "start_pos": (8, 1)
            }
        }
        return level

    def load_level(self, level_num):
        if level_num < 0:
            level_num = 0
        elif level_num >= len(self.levels):
            level_num = len(self.levels) - 1
            
        self.current_level = level_num
        level = self.levels[level_num]
        self.time_limit = level["time_limit"]
        self.time_left = self.time_limit
        
        self.wall_list = arcade.SpriteList()
        self.button_list = arcade.SpriteList()
        self.door_list = arcade.SpriteList()
        self.trap_list = arcade.SpriteList()
        
        self.knight_doors = arcade.SpriteList()
        self.wizard_doors = arcade.SpriteList()
        
        left_data = level["left_room"]
        self.load_room(left_data, is_left_room=True)
        
        right_data = level["right_room"]
        self.load_room(right_data, is_left_room=False)
        
        left_start = left_data["start_pos"]
        right_start = right_data["start_pos"]
        
        knight_x = left_start[0] * TILE_SIZE + TILE_SIZE // 2
        knight_y = UI_HEIGHT + left_start[1] * TILE_SIZE + TILE_SIZE // 2
        
        wizard_x = ROOM_WIDTH * TILE_SIZE + GAP + right_start[0] * TILE_SIZE + TILE_SIZE // 2
        wizard_y = UI_HEIGHT + right_start[1] * TILE_SIZE + TILE_SIZE // 2
        
        self.knight = Player(knight_x, knight_y, is_knight=True)
        self.wizard = Player(wizard_x, wizard_y, is_knight=False)
        
        self.knight_list = arcade.SpriteList()
        self.knight_list.append(self.knight)
        self.wizard_list = arcade.SpriteList()
        self.wizard_list.append(self.wizard)

        self.all_buttons_pressed = False
        
        self.keys_pressed.clear()
        
        self.game_state = PLAYING
        
        self.play_music(self.level_music)
    
    def load_room(self, room_data, is_left_room=True):
        if is_left_room:
            offset_x = 0
        else:
            offset_x = ROOM_WIDTH * TILE_SIZE + GAP
        
        for wall_pos in room_data["walls"]:
            x = offset_x + wall_pos[0] * TILE_SIZE + TILE_SIZE // 2
            y = UI_HEIGHT + wall_pos[1] * TILE_SIZE + TILE_SIZE // 2
            wall = Wall(x, y)
            self.wall_list.append(wall)
        
        for button_pos in room_data["buttons"]:
            x = offset_x + button_pos[0] * TILE_SIZE + TILE_SIZE // 2
            y = UI_HEIGHT + button_pos[1] * TILE_SIZE + TILE_SIZE // 2
            button = Button(x, y)
            self.button_list.append(button)
        
        for door_pos in room_data["doors"]:
            x = offset_x + door_pos[0] * TILE_SIZE + TILE_SIZE // 2
            y = UI_HEIGHT + door_pos[1] * TILE_SIZE + TILE_SIZE // 2
            door = Door(x, y)
            if is_left_room:
                self.knight_doors.append(door)
            else:
                self.wizard_doors.append(door)
            self.door_list.append(door)
        
        for trap_data in room_data["traps"]:
            if isinstance(trap_data, tuple):
                x = offset_x + trap_data[0] * TILE_SIZE + TILE_SIZE // 2
                y = UI_HEIGHT + trap_data[1] * TILE_SIZE + TILE_SIZE // 2
                trap = Trap(x, y)
            else:
                x = offset_x + trap_data["x"] * TILE_SIZE + TILE_SIZE // 2
                y = UI_HEIGHT + trap_data["y"] * TILE_SIZE + TILE_SIZE // 2
                move_x = trap_data.get("move_x", 0)
                move_y = trap_data.get("move_y", 0)
                speed = trap_data.get("speed", 0)
                trap = MovingTrap(x, y, move_offset=(move_x, move_y), move_speed=speed)
            self.trap_list.append(trap)
    
    def on_show(self):
        arcade.set_background_color(arcade.color.DARK_SLATE_GRAY)
    
    def on_draw(self):
        self.clear()
        
        arcade.draw_lrbt_rectangle_filled(
            0,
            SCREEN_WIDTH,
            UI_HEIGHT,
            SCREEN_HEIGHT - 128,
            (0, 29, 65)
        )
        
        arcade.draw_lrbt_rectangle_filled(
            0,
            SCREEN_WIDTH,
            SCREEN_HEIGHT - UI_HEIGHT,
            SCREEN_HEIGHT,
            arcade.color.BLACK
        )
        
        left_room_center = (ROOM_WIDTH * TILE_SIZE) // 2
        right_room_center = ROOM_WIDTH * TILE_SIZE + GAP + (ROOM_WIDTH * TILE_SIZE) // 2
        
        arcade.draw_text(
            f"Уровень: {self.current_level + 1}/{len(self.levels)}",
            SCREEN_WIDTH // 2,
            SCREEN_HEIGHT - UI_HEIGHT // 2,
            arcade.color.WHITE,
            28,
            anchor_x="center",
            anchor_y="center"
        )
        
        pressed_buttons = sum(1 for button in self.button_list if button.pressed)
        total_buttons = len(self.button_list)
        
        arcade.draw_text(
            f"Кнопки: {pressed_buttons}/{total_buttons}",
            SCREEN_WIDTH // 2 + 300,
            SCREEN_HEIGHT - UI_HEIGHT // 2,
            arcade.color.WHITE,
            28,
            anchor_x="center",
            anchor_y="center"
        )
        
        arcade.draw_text(
            "Комната Рыцаря",
            left_room_center,
            SCREEN_HEIGHT - UI_HEIGHT - 20,
            arcade.color.LIGHT_BLUE,
            24,
            anchor_x="center"
        )
        
        arcade.draw_text(
            "Комната Мага",
            right_room_center,
            SCREEN_HEIGHT - UI_HEIGHT - 20,
            arcade.color.LIGHT_CORAL,
            24,
            anchor_x="center"
        )
        
        self.draw_timer()
        
        for trap in self.trap_list:
            if isinstance(trap, MovingTrap) and trap.moving:
                start_x, start_y = trap.start_x, trap.start_y
                end_x = start_x + trap.offset_x
                end_y = start_y + trap.offset_y
                arcade.draw_line(start_x, start_y, end_x, end_y, arcade.color.BLACK, 3)
        
        self.wall_list.draw()
        self.button_list.draw()
        self.door_list.draw()
        self.trap_list.draw()
        
        if self.knight and self.knight.is_alive and not self.knight.entered_door:
            self.knight_list.draw()
        
        if self.wizard and self.wizard.is_alive and not self.wizard.entered_door:
            self.wizard_list.draw()
        
        if self.game_state == LEVEL_COMPLETE:
            arcade.draw_lrbt_rectangle_filled(
                SCREEN_WIDTH // 2 - 200,
                SCREEN_WIDTH // 2 + 200,
                SCREEN_HEIGHT // 2 - 100,
                SCREEN_HEIGHT // 2 + 100,
                arcade.color.DARK_GREEN
            )
            
            arcade.draw_text(
                "Уровень пройден!",
                SCREEN_WIDTH // 2,
                SCREEN_HEIGHT // 2 + 30,
                arcade.color.WHITE,
                32,
                anchor_x="center",
                anchor_y="center"
            )
            
            arcade.draw_text(
                "Нажмите ПРОБЕЛ для след. уровня",
                SCREEN_WIDTH // 2,
                SCREEN_HEIGHT // 2 - 30,
                arcade.color.WHITE,
                20,
                anchor_x="center",
                anchor_y="center"
            )
            
        elif self.game_state == GAME_OVER:
            arcade.draw_lrbt_rectangle_filled(
                SCREEN_WIDTH // 2 - 200,
                SCREEN_WIDTH // 2 + 200,
                SCREEN_HEIGHT // 2 - 100,
                SCREEN_HEIGHT // 2 + 100,
                arcade.color.DARK_RED
            )
            
            arcade.draw_text(
                "Поражение!",
                SCREEN_WIDTH // 2,
                SCREEN_HEIGHT // 2 + 30,
                arcade.color.WHITE,
                32,
                anchor_x="center",
                anchor_y="center"
            )
            
            if not self.knight.is_alive and not self.wizard.is_alive:
                death_reason = "Оба персонажа погибли!"
            elif not self.knight.is_alive:
                death_reason = "Рыцарь погиб!"
            elif not self.wizard.is_alive:
                death_reason = "Маг погиб!"
            else:
                death_reason = "Время вышло!"
                
            arcade.draw_text(
                death_reason,
                SCREEN_WIDTH // 2,
                SCREEN_HEIGHT // 2 - 10,
                arcade.color.WHITE,
                24,
                anchor_x="center",
                anchor_y="center"
            )
            
            arcade.draw_text(
                "Нажмите R для перезапуска",
                SCREEN_WIDTH // 2,
                SCREEN_HEIGHT // 2 - 60,
                arcade.color.WHITE,
                20,
                anchor_x="center",
                anchor_y="center"
            )
        
        elif self.game_state == VICTORY:
            arcade.draw_lrbt_rectangle_filled(
                0,
                SCREEN_WIDTH,
                0,
                SCREEN_HEIGHT,
                arcade.color.BLACK
            )
            
            arcade.draw_lrbt_rectangle_filled(
                SCREEN_WIDTH // 2 - 300,
                SCREEN_WIDTH // 2 + 300,
                SCREEN_HEIGHT // 2 - 200,
                SCREEN_HEIGHT // 2 + 200,
                arcade.color.DARK_GREEN
            )
            
            arcade.draw_lrbt_rectangle_outline(
                SCREEN_WIDTH // 2 - 300,
                SCREEN_WIDTH // 2 + 300,
                SCREEN_HEIGHT // 2 - 200,
                SCREEN_HEIGHT // 2 + 200,
                arcade.color.GOLD,
                5
            )
            
            arcade.draw_text(
                "ПОБЕДА!",
                SCREEN_WIDTH // 2,
                SCREEN_HEIGHT // 2 + 100,
                arcade.color.GOLD,
                64,
                anchor_x="center",
                anchor_y="center",
                bold=True
            )
            
            arcade.draw_text(
                "Вы прошли все уровни Подземелья!",
                SCREEN_WIDTH // 2,
                SCREEN_HEIGHT // 2 + 30,
                arcade.color.WHITE,
                28,
                anchor_x="center",
                anchor_y="center"
            )
            
            arcade.draw_text(
                "Рыцарь и Маг успешно выбрались",
                SCREEN_WIDTH // 2,
                SCREEN_HEIGHT // 2 - 20,
                arcade.color.LIGHT_BLUE,
                24,
                anchor_x="center",
                anchor_y="center"
            )
            
            arcade.draw_text(
                "из зеркального лабиринта",
                SCREEN_WIDTH // 2,
                SCREEN_HEIGHT // 2 - 50,
                arcade.color.LIGHT_CORAL,
                24,
                anchor_x="center",
                anchor_y="center"
            )
            
            arcade.draw_lrbt_rectangle_filled(
                SCREEN_WIDTH // 2 - 200,
                SCREEN_WIDTH // 2 - 20,
                SCREEN_HEIGHT // 2 - 150,
                SCREEN_HEIGHT // 2 - 100,
                arcade.color.DARK_BLUE
            )
            
            arcade.draw_text(
                "В меню (ESC)",
                SCREEN_WIDTH // 2 - 110,
                SCREEN_HEIGHT // 2 - 125,
                arcade.color.WHITE,
                22,
                anchor_x="center",
                anchor_y="center"
            )
            
            arcade.draw_lrbt_rectangle_filled(
                SCREEN_WIDTH // 2 + 20,
                SCREEN_WIDTH // 2 + 200,
                SCREEN_HEIGHT // 2 - 150,
                SCREEN_HEIGHT // 2 - 100,
                arcade.color.DARK_GREEN
            )
            
            arcade.draw_text(
                "Сыграть еще раз (R)",
                SCREEN_WIDTH // 2 + 110,
                SCREEN_HEIGHT // 2 - 125,
                arcade.color.WHITE,
                22,
                anchor_x="center",
                anchor_y="center"
            )
    
    def draw_timer(self):
        timer_width = 300
        timer_height = 40
        timer_x = SCREEN_WIDTH // 2 - 300
        timer_y = SCREEN_HEIGHT - UI_HEIGHT // 2
        
        progress = self.time_left / self.time_limit if self.time_limit > 0 else 0
        if progress < 0:
            progress = 0
        
        if progress > 0.5:
            timer_color = arcade.color.GREEN
        elif progress > 0.2:
            timer_color = arcade.color.YELLOW
        else:
            timer_color = arcade.color.RED
        
        arcade.draw_lrbt_rectangle_filled(
            timer_x - (timer_width / 2),
            timer_x + (timer_width / 2),
            timer_y - (timer_height / 2),
            timer_y + (timer_height / 2),
            arcade.color.DARK_GRAY
        )
        
        arcade.draw_lrbt_rectangle_filled(
            timer_x - (timer_width / 2),
            timer_x - (timer_width / 2) + (timer_width * progress),
            timer_y - (timer_height / 2) + 2,
            timer_y + (timer_height / 2) - 2,
            timer_color
        )
        
        arcade.draw_lrbt_rectangle_outline(
            timer_x - (timer_width / 2),
            timer_x + (timer_width / 2),
            timer_y - (timer_height / 2),
            timer_y + (timer_height / 2),
            arcade.color.WHITE,
            2
        )
        
        time_text = f"Время: {self.time_left:.1f} сек"
        arcade.draw_text(
            time_text,
            timer_x,
            timer_y,
            arcade.color.WHITE,
            24,
            anchor_x="center",
            anchor_y="center"
        )
    
    def update_player_movement(self):
        self.knight.change_x = 0
        self.knight.change_y = 0
        self.wizard.change_x = 0
        self.wizard.change_y = 0
        
        if arcade.key.W in self.keys_pressed:
            if self.knight.is_alive and not self.knight.entered_door:
                self.knight.change_y = PLAYER_SPEED
            if self.wizard.is_alive and not self.wizard.entered_door:
                self.wizard.change_y = PLAYER_SPEED
        
        if arcade.key.S in self.keys_pressed:
            if self.knight.is_alive and not self.knight.entered_door:
                self.knight.change_y = -PLAYER_SPEED
            if self.wizard.is_alive and not self.wizard.entered_door:
                self.wizard.change_y = -PLAYER_SPEED
            
        if arcade.key.A in self.keys_pressed:
            if self.knight.is_alive and not self.knight.entered_door:
                self.knight.change_x = -PLAYER_SPEED
            if self.wizard.is_alive and not self.wizard.entered_door:
                self.wizard.change_x = -PLAYER_SPEED
            
        if arcade.key.D in self.keys_pressed:
            if self.knight.is_alive and not self.knight.entered_door:
                self.knight.change_x = PLAYER_SPEED
            if self.wizard.is_alive and not self.wizard.entered_door:
                self.wizard.change_x = PLAYER_SPEED
    
    def check_collisions(self):
        knight_old_x, knight_old_y = self.knight.center_x, self.knight.center_y
        wizard_old_x, wizard_old_y = self.wizard.center_x, self.wizard.center_y
        
        self.knight.update()
        self.wizard.update()
        
        if self.knight.is_alive and not self.knight.entered_door:
            knight_wall_collisions = arcade.check_for_collision_with_list(self.knight, self.wall_list)
            if knight_wall_collisions:
                self.knight.center_x = knight_old_x
                self.knight.center_y = knight_old_y
                self.knight.change_x = 0
                self.knight.change_y = 0
            
        if self.wizard.is_alive and not self.wizard.entered_door:
            wizard_wall_collisions = arcade.check_for_collision_with_list(self.wizard, self.wall_list)
            if wizard_wall_collisions:
                self.wizard.center_x = wizard_old_x
                self.wizard.center_y = wizard_old_y
                self.wizard.change_x = 0
                self.wizard.change_y = 0
        
        if self.knight.is_alive and not self.knight.entered_door:
            knight_button_collisions = arcade.check_for_collision_with_list(self.knight, self.button_list)
            for button in knight_button_collisions:
                if button.press():
                    pass
                    
        if self.wizard.is_alive and not self.wizard.entered_door:
            wizard_button_collisions = arcade.check_for_collision_with_list(self.wizard, self.button_list)
            for button in wizard_button_collisions:
                if button.press():
                    pass
        
        for trap in self.trap_list:
            if trap.active:
                if self.knight.is_alive and not self.knight.entered_door:
                    knight_trap_collision = arcade.check_for_collision(self.knight, trap)
                    if knight_trap_collision:
                        self.knight.is_alive = False
                        
                if self.wizard.is_alive and not self.wizard.entered_door:
                    wizard_trap_collision = arcade.check_for_collision(self.wizard, trap)
                    if wizard_trap_collision:
                        self.wizard.is_alive = False
        
        if self.all_buttons_pressed:
            if self.knight.is_alive and not self.knight.entered_door:
                knight_door_collisions = arcade.check_for_collision_with_list(self.knight, self.knight_doors)
                if knight_door_collisions:
                    self.knight.entered_door = True
                    
            if self.wizard.is_alive and not self.wizard.entered_door:
                wizard_door_collisions = arcade.check_for_collision_with_list(self.wizard, self.wizard_doors)
                if wizard_door_collisions:
                    self.wizard.entered_door = True
    
    def on_update(self, delta_time):
        if self.game_state != PLAYING:
            return
            
        self.time_left -= delta_time
        
        if self.time_left <= 0:
            self.time_left = 0
            self.game_state = GAME_OVER
            self.play_music(self.gameover_music)
            return
        
        for trap in self.trap_list:
            if isinstance(trap, Trap) and not isinstance(trap, MovingTrap):
                trap.timer += delta_time
                if trap.timer >= trap.cycle_time:
                    trap.timer = 0
                    trap.active = not trap.active
                    trap.update_state()
            elif isinstance(trap, MovingTrap):
                trap.update_position(delta_time)
        
        self.update_player_movement()
        
        if (self.knight.is_alive and not self.knight.entered_door) or (self.wizard.is_alive and not self.wizard.entered_door):
            self.check_collisions()
        
        all_pressed = all(button.pressed for button in self.button_list)
        if all_pressed and not self.all_buttons_pressed:
            self.all_buttons_pressed = True
            for door in self.door_list:
                door.open()
        
        if self.all_buttons_pressed:
            knight_done = not self.knight.is_alive or self.knight.entered_door
            wizard_done = not self.wizard.is_alive or self.wizard.entered_door
            
            if knight_done and wizard_done:
                if self.knight.entered_door and self.wizard.entered_door:
                    self.game_state = LEVEL_COMPLETE
                else:
                    self.game_state = GAME_OVER
                    self.play_music(self.gameover_music)
                return
        
        if (not self.knight.is_alive and not self.knight.entered_door) or (not self.wizard.is_alive and not self.wizard.entered_door):
            self.game_state = GAME_OVER
            self.play_music(self.gameover_music)
    
    def on_key_press(self, key, modifiers):
        if key == arcade.key.N:
            self.current_level += 1
            if self.current_level >= len(self.levels):
                self.current_level = len(self.levels) - 1
            self.load_level(self.current_level)
            return
        elif key == arcade.key.P:
            self.current_level -= 1
            if self.current_level < 0:
                self.current_level = 0
            self.load_level(self.current_level)
            return
        
        if self.game_state == PLAYING:
            if key in [arcade.key.W, arcade.key.A, arcade.key.S, arcade.key.D]:
                self.keys_pressed.add(key)
                
            elif key == arcade.key.R:
                self.load_level(self.current_level)
                
        elif self.game_state == LEVEL_COMPLETE:
            if key == arcade.key.SPACE:
                if self.current_level == len(self.levels) - 1:
                    self.game_state = VICTORY
                    self.play_music(self.victory_music)
                else:
                    self.current_level += 1
                    self.load_level(self.current_level)
                
        elif self.game_state == GAME_OVER:
            if key == arcade.key.R:
                self.load_level(self.current_level)
        
        elif self.game_state == VICTORY:
            if key == arcade.key.R:
                self.current_level = 0
                self.load_level(self.current_level)
                
        if key == arcade.key.ESCAPE:
            self.stop_music()
            menu_view = MenuView()
            self.window.show_view(menu_view)
    
    def on_key_release(self, key, modifiers):
        if key in [arcade.key.W, arcade.key.A, arcade.key.S, arcade.key.D]:
            if key in self.keys_pressed:
                self.keys_pressed.remove(key)

def main():
    window = arcade.Window(SCREEN_WIDTH, SCREEN_HEIGHT, SCREEN_TITLE, resizable=True)
    menu_view = MenuView()
    window.show_view(menu_view)
    arcade.run()

if __name__ == "__main__":
    main()