import pygame
import random
import sys
import math
import os

# ─── Inisialisasi Pygame ─────────────────────────────────────
pygame.init()
pygame.mixer.pre_init(44100, -16, 2, 512)
pygame.mixer.init()

# ─── Konstanta ───────────────────────────────────────────────
SCREEN_W, SCREEN_H = 800, 600
FPS = 60

# Warna
BLACK      = (0,   0,   0)
WHITE      = (255, 255, 255)
CYAN       = (0,   255, 255)
RED        = (255, 50,  50)
YELLOW     = (255, 220, 0)
GREEN      = (50,  255, 100)
ORANGE     = (255, 140, 0)
PURPLE     = (180, 50,  255)
DARK_BLUE  = (5,   10,  30)
LIGHT_BLUE = (100, 180, 255)
GRAY       = (120, 120, 120)


# ══════════════════════════════════════════════════════════════
#  AUDIO MANAGER — mengelola semua suara dan musik
# ══════════════════════════════════════════════════════════════
class AudioManager:
    """
    Singleton untuk mengatur semua audio dalam game.
    - BGM: MUsic_PBO.mpeg (musik latar)
    - sfx_blaster: suara tembakan player
    - sfx_laser: suara tembakan musuh
    - sfx_fireball: suara kematian (musuh biasa & player)
    - sfx_explosion: suara kematian boss (elite enemy)
    - sfx_gameover: suara pixel game over (saat boss kalah)
    - sfx_static: static loop saat player mati
    """

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
        self._initialized = True

        base = os.path.dirname(os.path.abspath(__file__))

        self.sounds = {}
        sound_files = {
            "blaster":   "sfx_blaster.mp3",
            "laser":     "sfx_laser.mp3",
            "fireball":  "sfx_fireball.mp3",
            "explosion": "sfx_explosion.mp3",
            "gameover":  "sfx_gameover.mp3",
            "static":    "sfx_static.mp3",
        }

        for key, fname in sound_files.items():
            path = os.path.join(base, fname)
            if os.path.exists(path):
                try:
                    self.sounds[key] = pygame.mixer.Sound(path)
                except Exception as e:
                    print(f"[Audio] Gagal load {fname}: {e}")
            else:
                print(f"[Audio] File tidak ditemukan: {path}")

        # Volume default
        if "blaster"   in self.sounds: self.sounds["blaster"].set_volume(0.4)
        if "laser"     in self.sounds: self.sounds["laser"].set_volume(0.35)
        if "fireball"  in self.sounds: self.sounds["fireball"].set_volume(0.6)
        if "explosion" in self.sounds: self.sounds["explosion"].set_volume(0.8)
        if "gameover"  in self.sounds: self.sounds["gameover"].set_volume(0.9)
        if "static"    in self.sounds: self.sounds["static"].set_volume(0.5)

        # Channel khusus agar suara tidak saling tumpuk
        self.ch_blaster   = pygame.mixer.Channel(1)
        self.ch_laser     = pygame.mixer.Channel(2)
        self.ch_fireball  = pygame.mixer.Channel(3)
        self.ch_explosion = pygame.mixer.Channel(4)
        self.ch_gameover  = pygame.mixer.Channel(5)
        self.ch_static    = pygame.mixer.Channel(6)

        self.bgm_path = os.path.join(base, "MUsic_PBO.mpeg")
        self.static_playing = False
        self._load_bgm()

    def _load_bgm(self):
        if os.path.exists(self.bgm_path):
            try:
                pygame.mixer.music.load(self.bgm_path)
                pygame.mixer.music.set_volume(0.5)
            except Exception as e:
                print(f"[Audio] Gagal load BGM: {e}")

    def play_bgm(self):
        """Mulai putar musik latar secara loop."""
        try:
            pygame.mixer.music.play(-1)  # -1 = loop tak terbatas
        except Exception as e:
            print(f"[Audio] Gagal play BGM: {e}")

    def stop_bgm(self):
        pygame.mixer.music.stop()

    def play_blaster(self):
        """Suara tembakan player."""
        if "blaster" in self.sounds:
            self.ch_blaster.play(self.sounds["blaster"])

    def play_laser(self):
        """Suara tembakan musuh."""
        if "laser" in self.sounds:
            self.ch_laser.play(self.sounds["laser"])

    def play_fireball(self):
        """Suara kematian musuh biasa atau player."""
        if "fireball" in self.sounds:
            self.ch_fireball.play(self.sounds["fireball"])

    def play_explosion_boss(self):
        """Suara ledakan + game over saat boss (elite) mati."""
        if "explosion" in self.sounds:
            self.ch_explosion.play(self.sounds["explosion"])
        if "gameover" in self.sounds:
            # Tunda sedikit agar tidak tumpuk
            pygame.time.set_timer(pygame.USEREVENT + 1, 600, loops=1)

    def play_gameover_sfx(self):
        if "gameover" in self.sounds:
            self.ch_gameover.play(self.sounds["gameover"])

    def start_static_loop(self):
        """Putar static noise loop saat player mati."""
        if not self.static_playing and "static" in self.sounds:
            self.stop_bgm()
            self.ch_static.play(self.sounds["static"], loops=-1)
            self.static_playing = True

    def stop_static_loop(self):
        """Hentikan static loop (misal saat restart)."""
        if self.static_playing:
            self.ch_static.stop()
            self.static_playing = False

    def restart_audio(self):
        """Reset audio ke kondisi awal (dipanggil saat restart game)."""
        self.stop_static_loop()
        pygame.mixer.music.stop()
        pygame.time.set_timer(pygame.USEREVENT + 1, 0)  # cancel timer
        self._load_bgm()
        self.play_bgm()


# Global audio manager
audio = AudioManager()


# ══════════════════════════════════════════════════════════════
#  BASE CLASS — semua objek game turun dari sini
# ══════════════════════════════════════════════════════════════
class GameObject:
    def __init__(self, x: float, y: float, width: int, height: int, color: tuple):
        self.x      = float(x)
        self.y      = float(y)
        self.width  = width
        self.height = height
        self.color  = color
        self.alive  = True
        self.vel_x  = 0.0
        self.vel_y  = 0.0

    def get_rect(self) -> pygame.Rect:
        return pygame.Rect(int(self.x), int(self.y), self.width, self.height)

    def collides_with(self, other: "GameObject") -> bool:
        return self.alive and other.alive and self.get_rect().colliderect(other.get_rect())

    def update(self, dt: float):
        self.x += self.vel_x * dt
        self.y += self.vel_y * dt

    def draw(self, surface: pygame.Surface):
        if self.alive:
            pygame.draw.rect(surface, self.color, self.get_rect())

    def is_alive(self) -> bool:
        return self.alive

    def destroy(self):
        self.alive = False


# ══════════════════════════════════════════════════════════════
#  BULLET
# ══════════════════════════════════════════════════════════════
class Bullet(GameObject):
    def __init__(self, x: float, y: float, direction: int = -1,
                 color: tuple = CYAN, speed: float = 500):
        super().__init__(x, y, 4, 14, color)
        self.vel_y    = direction * speed
        self.direction = direction

    def update(self, dt: float):
        super().update(dt)
        if self.y < -20 or self.y > SCREEN_H + 20:
            self.destroy()

    def draw(self, surface: pygame.Surface):
        if not self.alive:
            return
        rect = self.get_rect()
        pygame.draw.rect(surface, self.color, rect, border_radius=2)
        glow_surf = pygame.Surface((self.width + 4, self.height + 4), pygame.SRCALPHA)
        r, g, b = self.color
        pygame.draw.rect(glow_surf, (r, g, b, 60),
                         glow_surf.get_rect(), border_radius=3)
        surface.blit(glow_surf, (rect.x - 2, rect.y - 2))


# ══════════════════════════════════════════════════════════════
#  PLAYER
# ══════════════════════════════════════════════════════════════
class Player(GameObject):
    SPEED          = 280
    SHOOT_COOLDOWN = 0.18
    INVINCIBLE_TIME = 2.0

    def __init__(self, x: float, y: float):
        super().__init__(x, y, 40, 36, CYAN)
        self.max_hp         = 3
        self.hp             = self.max_hp
        self.score          = 0
        self.shoot_timer    = 0.0
        self.invincible     = 0.0
        self.blink_timer    = 0.0
        self.blink_visible  = True
        self.bullets        : list[Bullet] = []
        self.power_level    = 1
        self.power_timer    = 0.0
        self._dead_sfx_played = False  # pastikan static hanya sekali

    def update(self, dt: float, keys):
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            self.x -= self.SPEED * dt
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            self.x += self.SPEED * dt
        if keys[pygame.K_UP] or keys[pygame.K_w]:
            self.y -= self.SPEED * dt
        if keys[pygame.K_DOWN] or keys[pygame.K_s]:
            self.y += self.SPEED * dt

        self.x = max(0, min(SCREEN_W - self.width, self.x))
        self.y = max(SCREEN_H // 2, min(SCREEN_H - self.height, self.y))

        self.shoot_timer -= dt
        if (keys[pygame.K_SPACE] or keys[pygame.K_z]) and self.shoot_timer <= 0:
            self._shoot()
            self.shoot_timer = self.SHOOT_COOLDOWN

        if self.invincible > 0:
            self.invincible -= dt
            self.blink_timer += dt
            if self.blink_timer >= 0.1:
                self.blink_visible = not self.blink_visible
                self.blink_timer = 0.0
        else:
            self.blink_visible = True

        if self.power_timer > 0:
            self.power_timer -= dt
            if self.power_timer <= 0:
                self.power_level = 1

        for b in self.bullets:
            b.update(dt)
        self.bullets = [b for b in self.bullets if b.alive]

    def _shoot(self):
        cx = self.x + self.width // 2 - 2
        audio.play_blaster()  # ← suara tembakan player
        if self.power_level == 1:
            self.bullets.append(Bullet(cx, self.y - 10, direction=-1, color=CYAN))
        else:
            self.bullets.append(Bullet(cx - 12, self.y, direction=-1, color=CYAN, speed=480))
            self.bullets.append(Bullet(cx, self.y - 10, direction=-1, color=YELLOW, speed=500))
            self.bullets.append(Bullet(cx + 12, self.y, direction=-1, color=CYAN, speed=480))

    def take_damage(self):
        if self.invincible > 0:
            return
        self.hp -= 1
        self.invincible = self.INVINCIBLE_TIME
        self.blink_visible = True
        self.blink_timer = 0.0
        if self.hp <= 0:
            self.destroy()

    def on_death(self):
        """Dipanggil tepat saat player mati — mainkan fireball lalu static loop."""
        if not self._dead_sfx_played:
            self._dead_sfx_played = True
            audio.play_fireball()
            # Tunda sedikit sebelum static mulai agar fireball terdengar
            pygame.time.set_timer(pygame.USEREVENT + 2, 400, loops=1)

    def activate_power(self):
        self.power_level = 2
        self.power_timer = 8.0

    def draw(self, surface: pygame.Surface):
        if not self.alive or not self.blink_visible:
            return
        x, y = int(self.x), int(self.y)
        w, h = self.width, self.height
        pygame.draw.polygon(surface, CYAN, [
            (x + w // 2, y),
            (x + w,      y + h),
            (x + w // 2, y + h - 8),
            (x,          y + h),
        ])
        pygame.draw.polygon(surface, WHITE, [
            (x + w // 2, y + 4),
            (x + w // 2 + 6, y + h - 10),
            (x + w // 2,     y + h - 8),
            (x + w // 2 - 6, y + h - 10),
        ])
        glow_color = YELLOW if self.power_level == 2 else ORANGE
        pygame.draw.ellipse(surface, glow_color,
                            (x + w // 2 - 6, y + h - 6, 12, 8))
        for b in self.bullets:
            b.draw(surface)

    def draw_hud(self, surface: pygame.Surface):
        font_s = pygame.font.SysFont("consolas", 18, bold=True)
        for i in range(self.max_hp):
            color = RED if i < self.hp else GRAY
            pygame.draw.polygon(surface, color, [
                (20 + i * 28 + 10, 15),
                (20 + i * 28 + 20, 30),
                (20 + i * 28 + 10, 26),
                (20 + i * 28,      30),
            ])
        if self.power_level == 2:
            txt = font_s.render(f"SPREAD SHOT  {self.power_timer:.1f}s", True, YELLOW)
            surface.blit(txt, (20, 40))


# ══════════════════════════════════════════════════════════════
#  ENEMY
# ══════════════════════════════════════════════════════════════
class Enemy(GameObject):
    SHOOT_INTERVAL = 2.5

    def __init__(self, x: float, y: float,
                 hp: int = 1, speed: float = 120, color: tuple = RED,
                 score_value: int = 10):
        super().__init__(x, y, 36, 30, color)
        self.hp           = hp
        self.vel_y        = speed
        self.score_value  = score_value
        self.shoot_timer  = random.uniform(0.5, self.SHOOT_INTERVAL)
        self.bullets      : list[Bullet] = []
        self.amplitude    = random.uniform(30, 70)
        self.freq         = random.uniform(1.5, 3.0)
        self.origin_x     = x
        self.time         = 0.0

    def update(self, dt: float):
        self.time  += dt
        self.x      = self.origin_x + self.amplitude * math.sin(self.freq * self.time)
        self.y     += self.vel_y * dt
        self.origin_x = self.x - self.amplitude * math.sin(self.freq * self.time)

        self.shoot_timer -= dt
        if self.shoot_timer <= 0:
            self._shoot()
            self.shoot_timer = self.SHOOT_INTERVAL + random.uniform(-0.5, 0.5)

        for b in self.bullets:
            b.update(dt)
        self.bullets = [b for b in self.bullets if b.alive]

        if self.y > SCREEN_H + 10:
            self.destroy()

    def _shoot(self):
        cx = self.x + self.width // 2 - 2
        audio.play_laser()  # ← suara tembakan musuh
        self.bullets.append(Bullet(cx, self.y + self.height,
                                   direction=1, color=RED, speed=250))

    def take_hit(self) -> bool:
        self.hp -= 1
        if self.hp <= 0:
            self.destroy()
            return True
        return False

    def draw(self, surface: pygame.Surface):
        if not self.alive:
            return
        x, y = int(self.x), int(self.y)
        w, h = self.width, self.height
        pygame.draw.polygon(surface, self.color, [
            (x,          y),
            (x + w,      y),
            (x + w - 6,  y + h),
            (x + 6,      y + h),
        ])
        pygame.draw.circle(surface, YELLOW, (x + w // 2, y + 10), 5)
        pygame.draw.circle(surface, BLACK,  (x + w // 2, y + 10), 3)
        for b in self.bullets:
            b.draw(surface)


# ══════════════════════════════════════════════════════════════
#  ELITE ENEMY (BOSS) — subclass Enemy
# ══════════════════════════════════════════════════════════════
class EliteEnemy(Enemy):
    SHOOT_INTERVAL = 1.8

    def __init__(self, x: float, y: float):
        super().__init__(x, y, hp=3, speed=90, color=PURPLE, score_value=30)
        self.width  = 44
        self.height = 38

    def _shoot(self):
        cx = self.x + self.width // 2 - 2
        cy = self.y + self.height
        audio.play_laser()  # ← suara tembakan boss juga laser
        for angle in [-20, 0, 20]:
            rad   = math.radians(90 + angle)
            vx    = math.cos(rad) * 220
            vy    = math.sin(rad) * 220
            b     = Bullet(cx, cy, direction=1, color=ORANGE, speed=1)
            b.vel_x = vx
            b.vel_y = vy
            self.bullets.append(b)

    def draw(self, surface: pygame.Surface):
        if not self.alive:
            return
        x, y = int(self.x), int(self.y)
        w, h = self.width, self.height
        pygame.draw.polygon(surface, PURPLE, [
            (x + w // 2, y),
            (x + w,      y + h // 2),
            (x + w - 4,  y + h),
            (x + 4,      y + h),
            (x,          y + h // 2),
        ])
        bar_w = int(w * (self.hp / 3))
        pygame.draw.rect(surface, GRAY, (x, y - 8, w, 5))
        pygame.draw.rect(surface, RED,  (x, y - 8, bar_w, 5))
        pygame.draw.circle(surface, YELLOW, (x + w // 2, y + 16), 7)
        pygame.draw.circle(surface, BLACK,  (x + w // 2, y + 16), 4)
        for b in self.bullets:
            b.draw(surface)


# ─── MEGA BOSS (Versi Hexagon / Segi Enam) ──────────────
class MegaBoss(EliteEnemy):
    def __init__(self, x: float, y: float):
        # Memanggil init induk
        super().__init__(x, y)
        self.width = 120
        self.height = 110
        self.hp = 30
        self.color = PURPLE
        self.score_value = 500
        self.SHOOT_INTERVAL = 0.8

    def _shoot(self):
        cx = self.x + self.width // 2
        cy = self.y + self.height // 2
        audio.play_laser()
        for angle in range(0, 360, 45):
            rad = math.radians(angle)
            vx = math.cos(rad) * 300
            vy = math.sin(rad) * 300
            b = Bullet(cx, cy, direction=1, color=ORANGE, speed=1)
            b.vel_x = vx
            b.vel_y = vy
            self.bullets.append(b)

    def update(self, dt: float):
        self.time += dt
        # Gerakan horizontal mengayun
        self.x = self.origin_x + (SCREEN_W // 3) * math.sin(self.freq * 0.5 * self.time)
        # Turun perlahan sampai batas y=50
        if self.y < 50:
            self.y += self.vel_y * dt

        self.shoot_timer -= dt
        if self.shoot_timer <= 0:
            self._shoot()
            self.shoot_timer = self.SHOOT_INTERVAL

        for b in self.bullets:
            b.update(dt)
        self.bullets = [b for b in self.bullets if b.alive]

    # --- FUNGSI DRAW BARU (BENTUK SEGI ENAM) ---
    def draw(self, surface: pygame.Surface):
        if not self.alive: return

        x, y = int(self.x), int(self.y)
        w, h = self.width, self.height
        cx, cy = x + w // 2, y + h // 2
        radius = w // 2

        # Menghitung 6 titik sudut untuk Segi Enam
        points = []
        for i in range(6):
            angle_deg = 60 * i - 30  # -30 agar ujungnya tajam di atas
            angle_rad = math.radians(angle_deg)
            px = cx + radius * math.cos(angle_rad)
            py = cy + radius * math.sin(angle_rad)
            points.append((px, py))

        # 1. Gambar badan utama (Segi Enam)
        pygame.draw.polygon(surface, self.color, points)

        # 2. Gambar garis tepi (Outline) agar terlihat metalik
        pygame.draw.polygon(surface, WHITE, points, 3)

        # 3. Gambar 'Inti' energi di tengah (Lingkaran)
        pygame.draw.circle(surface, CYAN, (cx, cy), 20)
        pygame.draw.circle(surface, WHITE, (cx, cy), 10)

        # 4. Health Bar (Disesuaikan agar rapi di atas hexagon)
        bar_w = int(w * (self.hp / 30))
        pygame.draw.rect(surface, GRAY, (x, y - 25, w, 10))
        pygame.draw.rect(surface, GREEN, (x, y - 25, bar_w, 10))

        # 5. Gambar peluru milik boss
        for b in self.bullets:
            b.draw(surface)

# ══════════════════════════════════════════════════════════════
#  POWERUP
# ══════════════════════════════════════════════════════════════
class PowerUp(GameObject):
    def __init__(self, x: float, y: float, kind: str = "spread"):
        color = YELLOW if kind == "spread" else GREEN
        super().__init__(x, y, 22, 22, color)
        self.kind    = kind
        self.vel_y   = 100
        self.spin    = 0.0

    def update(self, dt: float):
        super().update(dt)
        self.spin += dt * 90
        if self.y > SCREEN_H + 10:
            self.destroy()

    def draw(self, surface: pygame.Surface):
        if not self.alive:
            return
        cx = int(self.x + self.width // 2)
        cy = int(self.y + self.height // 2)
        r  = self.width // 2
        points = []
        for i in range(8):
            angle = math.radians(self.spin + i * 45)
            radius = r if i % 2 == 0 else r // 2
            points.append((cx + radius * math.cos(angle),
                            cy + radius * math.sin(angle)))
        pygame.draw.polygon(surface, self.color, points)
        font = pygame.font.SysFont("consolas", 10, bold=True)
        label = "S" if self.kind == "spread" else "H"
        txt = font.render(label, True, BLACK)
        surface.blit(txt, (cx - txt.get_width() // 2, cy - txt.get_height() // 2))


# ══════════════════════════════════════════════════════════════
#  EXPLOSION — efek visual
# ══════════════════════════════════════════════════════════════
class Explosion:
    def __init__(self, x: float, y: float, color: tuple = ORANGE, size: int = 30):
        self.x       = x
        self.y       = y
        self.color   = color
        self.size    = size
        self.timer   = 0.0
        self.duration = 0.35
        self.particles = [
            {
                "x": x, "y": y,
                "vx": random.uniform(-120, 120),
                "vy": random.uniform(-120, 120),
                "r":  random.randint(2, 6),
            }
            for _ in range(14)
        ]

    def update(self, dt: float):
        self.timer += dt
        for p in self.particles:
            p["x"] += p["vx"] * dt
            p["y"] += p["vy"] * dt

    def draw(self, surface: pygame.Surface):
        alpha = max(0, 1 - self.timer / self.duration)
        r, g, b = self.color
        for p in self.particles:
            color = (int(r * alpha), int(g * alpha), int(b * alpha))
            if sum(color) > 10:
                pygame.draw.circle(surface, color, (int(p["x"]), int(p["y"])), p["r"])

    def is_done(self) -> bool:
        return self.timer >= self.duration


# ══════════════════════════════════════════════════════════════
#  STARFIELD
# ══════════════════════════════════════════════════════════════
class Starfield:
    def __init__(self, count: int = 120):
        self.stars = [
            {
                "x":     random.randint(0, SCREEN_W),
                "y":     random.randint(0, SCREEN_H),
                "speed": random.uniform(30, 130),
                "size":  random.choice([1, 1, 1, 2]),
                "bright": random.randint(100, 255),
            }
            for _ in range(count)
        ]

    def update(self, dt: float):
        for s in self.stars:
            s["y"] += s["speed"] * dt
            if s["y"] > SCREEN_H:
                s["y"] = 0
                s["x"] = random.randint(0, SCREEN_W)

    def draw(self, surface: pygame.Surface):
        for s in self.stars:
            c = s["bright"]
            pygame.draw.circle(surface, (c, c, c),
                               (int(s["x"]), int(s["y"])), s["size"])


# ══════════════════════════════════════════════════════════════
#  GAME — controller utama
# ══════════════════════════════════════════════════════════════
class Game:
    def __init__(self):
        self.screen  = pygame.display.set_mode((SCREEN_W, SCREEN_H))
        pygame.display.set_caption("⭐ STAR DEFENDER ⭐")
        self.clock   = pygame.time.Clock()

        self.font_lg = pygame.font.SysFont("consolas", 48, bold=True)
        self.font_md = pygame.font.SysFont("consolas", 28, bold=True)
        self.font_sm = pygame.font.SysFont("consolas", 18)

        self._reset()

    def _reset(self):
        self.player      = Player(SCREEN_W // 2 - 20, SCREEN_H - 80)
        self.enemies     : list[Enemy]    = []
        self.powerups    : list[PowerUp]  = []
        self.explosions  : list[Explosion] = []
        self.starfield   = Starfield()

        self.wave        = 1
        self.spawn_timer = 0.0
        self.spawn_interval = 1.2
        self.enemies_spawned = 0
        self.enemies_per_wave = 8
        self.wave_clear_timer = 0.0
        self.between_waves   = False

        self.running   = True
        self.game_over = False
        self.paused    = False
        self.high_score = getattr(self, "high_score", 0)

        self._player_death_triggered = False  # flag untuk death sequence

    def _spawn_enemy(self):
        x     = random.randint(20, SCREEN_W - 60)
        elite = (self.wave >= 3 and random.random() < 0.25)
        if elite:
            self.enemies.append(EliteEnemy(x, -40))
        else:
            speed = 100 + self.wave * 15
            hp    = 1 + (self.wave - 1) // 3
            self.enemies.append(Enemy(x, -40, hp=hp, speed=speed))
        self.enemies_spawned += 1

    def _spawn_mega_boss(self):
        # Muncul di tengah atas layar
        self.enemies.append(MegaBoss(SCREEN_W // 2 - 50, -100))
        self.enemies_spawned += 1

    def _maybe_spawn_powerup(self, x: float, y: float):
        if random.random() < 0.30:
            kind = random.choice(["spread", "heal"])
            self.powerups.append(PowerUp(x, y, kind))

    def _check_collisions(self):
        p = self.player

        # Peluru player ↔ musuh
        for bullet in p.bullets[:]:
            for enemy in self.enemies[:]:
                if bullet.collides_with(enemy):
                    bullet.destroy()
                    is_elite = isinstance(enemy, EliteEnemy)
                    killed = enemy.take_hit()
                    if killed:
                        if is_elite:
                            # BOSS mati: explosion + gameover sfx
                            audio.play_explosion_boss()
                        else:
                            # Musuh biasa mati: fireball
                            audio.play_fireball()
                        self.explosions.append(
                            Explosion(enemy.x + enemy.width // 2,
                                      enemy.y + enemy.height // 2,
                                      color=enemy.color))
                        p.score += enemy.score_value
                        self._maybe_spawn_powerup(
                            enemy.x + enemy.width // 2,
                            enemy.y + enemy.height // 2)
                    else:
                        # Kena tapi belum mati: fireball kecil
                        self.explosions.append(
                            Explosion(enemy.x + enemy.width // 2,
                                      enemy.y + enemy.height // 2,
                                      color=enemy.color))
                    break

        # Peluru musuh ↔ player
        for enemy in self.enemies:
            for bullet in enemy.bullets[:]:
                if bullet.collides_with(p):
                    bullet.destroy()
                    p.take_damage()
                    self.explosions.append(
                        Explosion(p.x + p.width // 2,
                                  p.y + p.height // 2,
                                  color=RED, size=20))

        # Musuh ↔ player (tabrak langsung)
        for enemy in self.enemies:
            if enemy.collides_with(p):
                enemy.destroy()
                p.take_damage()
                self.explosions.append(
                    Explosion(enemy.x + enemy.width // 2,
                              enemy.y + enemy.height // 2,
                              color=enemy.color))

        # Powerup ↔ player
        for pu in self.powerups[:]:
            if pu.collides_with(p):
                if pu.kind == "spread":
                    p.activate_power()
                elif pu.kind == "heal" and p.hp < p.max_hp:
                    p.hp += 1
                self.explosions.append(
                    Explosion(pu.x + pu.width // 2,
                              pu.y + pu.height // 2,
                              color=pu.color, size=20))
                pu.destroy()

    def _update(self, dt: float, keys):
        self.starfield.update(dt)

        if self.game_over or self.paused:
            return

        self.player.update(dt, keys)

        # Wave management
        if not self.between_waves:
            self.spawn_timer -= dt
            if (self.spawn_timer <= 0 and
                    self.enemies_spawned < self.enemies_per_wave):
                self._spawn_enemy()
                self.spawn_timer = self.spawn_interval
            dead_enemies = [e for e in self.enemies if not e.alive]
            all_spawned  = self.enemies_spawned >= self.enemies_per_wave
            on_screen    = [e for e in self.enemies if e.alive]
            if all_spawned and not on_screen:
                self.between_waves    = True
                self.wave_clear_timer = 2.5
        else:
            self.wave_clear_timer -= dt
            if self.wave_clear_timer <= 0:
                self.wave            += 1
                self.enemies_spawned  = 0
                self.enemies_per_wave = 8 + self.wave * 2
                self.spawn_interval   = max(0.5, 1.2 - self.wave * 0.08)
                self.between_waves    = False
                # Tambahkan ini di bawah self.between_waves = False
                if self.wave % 5 == 0:
                    self._spawn_mega_boss()

        for enemy in self.enemies:
            enemy.update(dt)
        for pu in self.powerups:
            pu.update(dt)
        for exp in self.explosions:
            exp.update(dt)

        self._check_collisions()

        self.enemies    = [e for e in self.enemies    if e.alive]
        self.powerups   = [p for p in self.powerups   if p.alive]
        self.explosions = [e for e in self.explosions if not e.is_done()]

        # Game over check
        if not self.player.alive and not self._player_death_triggered:
            self._player_death_triggered = True
            self.game_over = True
            self.high_score = max(self.high_score, self.player.score)
            self.explosions.append(
                Explosion(self.player.x + 20, self.player.y + 18,
                          color=CYAN, size=50))
            self.player.on_death()  # ← fireball + jadwal static loop

    def _draw(self):
        self.screen.fill(DARK_BLUE)
        self.starfield.draw(self.screen)

        for enemy in self.enemies:
            enemy.draw(self.screen)
        for pu in self.powerups:
            pu.draw(self.screen)
        self.player.draw(self.screen)
        for exp in self.explosions:
            exp.draw(self.screen)

        self._draw_hud()

        if self.between_waves:
            self._draw_wave_clear()
        if self.paused:
            self._draw_pause()
        if self.game_over:
            self._draw_game_over()

        pygame.display.flip()

    def _draw_hud(self):
        self.player.draw_hud(self.screen)
        score_txt = self.font_md.render(f"SCORE  {self.player.score:06d}", True, WHITE)
        self.screen.blit(score_txt, (SCREEN_W - score_txt.get_width() - 20, 10))
        wave_txt = self.font_sm.render(f"WAVE {self.wave}", True, LIGHT_BLUE)
        self.screen.blit(wave_txt, (SCREEN_W // 2 - wave_txt.get_width() // 2, 12))
        hs_txt = self.font_sm.render(f"BEST {self.high_score:06d}", True, GRAY)
        self.screen.blit(hs_txt, (SCREEN_W - hs_txt.get_width() - 20, 40))

    def _draw_wave_clear(self):
        overlay = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 100))
        self.screen.blit(overlay, (0, 0))
        txt1 = self.font_lg.render("WAVE CLEAR!", True, YELLOW)
        txt2 = self.font_md.render(f"Preparing Wave {self.wave + 1}...", True, WHITE)
        self.screen.blit(txt1, (SCREEN_W // 2 - txt1.get_width() // 2, 220))
        self.screen.blit(txt2, (SCREEN_W // 2 - txt2.get_width() // 2, 290))

    def _draw_pause(self):
        overlay = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 140))
        self.screen.blit(overlay, (0, 0))
        txt  = self.font_lg.render("PAUSED", True, WHITE)
        hint = self.font_sm.render("Press P to resume", True, GRAY)
        self.screen.blit(txt,  (SCREEN_W // 2 - txt.get_width() // 2,  230))
        self.screen.blit(hint, (SCREEN_W // 2 - hint.get_width() // 2, 300))

    def _draw_game_over(self):
        overlay = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 160))
        self.screen.blit(overlay, (0, 0))

        go_txt    = self.font_lg.render("GAME OVER", True, RED)
        score_txt = self.font_md.render(f"Score: {self.player.score:06d}", True, WHITE)
        best_txt  = self.font_md.render(f"Best:  {self.high_score:06d}", True, YELLOW)
        wave_txt  = self.font_sm.render(f"Reached Wave {self.wave}", True, LIGHT_BLUE)
        hint_txt  = self.font_sm.render("Press R to Restart  |  ESC to Quit", True, GRAY)

        self.screen.blit(go_txt,    (SCREEN_W // 2 - go_txt.get_width() // 2,    160))
        self.screen.blit(score_txt, (SCREEN_W // 2 - score_txt.get_width() // 2, 230))
        self.screen.blit(best_txt,  (SCREEN_W // 2 - best_txt.get_width() // 2,  270))
        self.screen.blit(wave_txt,  (SCREEN_W // 2 - wave_txt.get_width() // 2,  320))
        self.screen.blit(hint_txt,  (SCREEN_W // 2 - hint_txt.get_width() // 2,  380))

    def _show_title_screen(self):
        sf    = Starfield()
        spin  = 0.0
        clock = pygame.time.Clock()
        audio.play_bgm()  # ← mulai BGM dari title screen
        while True:
            dt = clock.tick(FPS) / 1000
            sf.update(dt)
            spin += dt * 30

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit(); sys.exit()
                if event.type == pygame.KEYDOWN:
                    if event.key in (pygame.K_RETURN, pygame.K_SPACE):
                        return
                    if event.key == pygame.K_ESCAPE:
                        pygame.quit(); sys.exit()

            self.screen.fill(DARK_BLUE)
            sf.draw(self.screen)

            title = self.font_lg.render("STAR DEFENDER", True, CYAN)
            sub   = self.font_md.render("Space Shooter", True, LIGHT_BLUE)
            ctrl  = self.font_sm.render("WASD / ← → ↑ ↓  Move   |   SPACE  Shoot", True, WHITE)
            ctrl2 = self.font_sm.render("P  Pause   |   R  Restart", True, GRAY)
            start = self.font_md.render("Press ENTER or SPACE to Start", True, YELLOW)

            self.screen.blit(title, (SCREEN_W // 2 - title.get_width() // 2, 150))
            self.screen.blit(sub,   (SCREEN_W // 2 - sub.get_width() // 2,   215))
            self.screen.blit(ctrl,  (SCREEN_W // 2 - ctrl.get_width() // 2,  340))
            self.screen.blit(ctrl2, (SCREEN_W // 2 - ctrl2.get_width() // 2, 368))

            if int(pygame.time.get_ticks() / 600) % 2 == 0:
                self.screen.blit(start, (SCREEN_W // 2 - start.get_width() // 2, 450))

            cx, cy = SCREEN_W // 2, 290
            pygame.draw.polygon(self.screen, CYAN, [
                (cx, cy - 20), (cx + 20, cy + 10),
                (cx + 8, cy + 4), (cx - 8, cy + 4), (cx - 20, cy + 10)
            ])

            pygame.display.flip()

    def run(self):
        self._show_title_screen()

        while True:
            dt   = self.clock.tick(FPS) / 1000
            keys = pygame.key.get_pressed()

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit(); sys.exit()

                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        pygame.quit(); sys.exit()
                    if event.key == pygame.K_p and not self.game_over:
                        self.paused = not self.paused
                    if event.key == pygame.K_r and self.game_over:
                        audio.restart_audio()  # ← reset & restart BGM
                        self._reset()

                # Timer event: tunda gameover sfx saat boss mati
                if event.type == pygame.USEREVENT + 1:
                    audio.play_gameover_sfx()

                # Timer event: mulai static loop setelah player mati
                if event.type == pygame.USEREVENT + 2:
                    audio.start_static_loop()

            self._update(dt, keys)
            self._draw()


# ── Entry point ───────────────────────────────────────────────
if __name__ == "__main__":
    game = Game()
    game.run()
