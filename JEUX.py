# Créé par Dix, le 24/11/2025 en Python 3.7
import math
import random
import sys
import pygame
from pygame.math import Vector2

pygame.init()

# --- CONFIG ---
WIDTH, HEIGHT = 450, 750
FPS = 120

PUCK_RADIUS = 12
PUCK_MASS = 1.0
PUCK_RESTITUTION = 0.98
PUCK_MAX_SPEED = 1300
AIR_DAMPING = 0.9988

PADDLE_RADIUS = 24
PADDLE_MASS = 2.0
PADDLE_MAX_SPEED = 900
PADDLE_HIT_SPIN = 0.3

GOAL_WIDTH = 150
GOAL_DEPTH = 12

WHITE = (255, 255, 255)
BLACK = (20, 20, 20)
RED = (230, 30, 30)
BLUE = (50, 160, 255)
ICE = (210, 235, 255)
GRAY = (100, 100, 100)

screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Air Hockey — Obstacles & AI Levels")
clock = pygame.time.Clock()

font = pygame.font.SysFont(None, 24)
bigfont = pygame.font.SysFont(None, 42)
titlefont = pygame.font.SysFont(None, 60)

def clamp(v, a, b):
    return max(a, min(b, v))

# --- CLASSES ---

class Puck:
    def __init__(self, pos):
        self.pos = Vector2(pos)
        angle = random.uniform(0, 2 * math.pi)
        self.vel = Vector2(math.cos(angle), math.sin(angle)) * random.uniform(200, 300)
        self.radius = PUCK_RADIUS

    def update(self, dt):
        self.pos += self.vel * dt
        self.vel *= AIR_DAMPING ** (dt * FPS)
        if self.vel.length() > PUCK_MAX_SPEED:
            self.vel.scale_to_length(PUCK_MAX_SPEED)

    def draw(self, surf):
        pygame.draw.circle(surf, BLACK, self.pos, self.radius + 2)
        pygame.draw.circle(surf, WHITE, self.pos, self.radius)

class Paddle:
    def __init__(self, pos, color):
        self.pos = Vector2(pos)
        self.prev = Vector2(pos)
        self.vel = Vector2(0, 0)
        self.color = color
        self.radius = PADDLE_RADIUS

    def update_vel(self, dt):
        self.vel = (self.pos - self.prev) / max(dt, 1e-6)
        if self.vel.length() > PADDLE_MAX_SPEED:
            self.vel.scale_to_length(PADDLE_MAX_SPEED)
        self.prev = Vector2(self.pos)

    def draw(self, surf):
        pygame.draw.circle(surf, BLACK, self.pos, self.radius + 3)
        pygame.draw.circle(surf, self.color, self.pos, self.radius)

class AI:
    def __init__(self, pad, level='moyen'):
        self.pad = pad
        # Définir vitesse et anticipation selon le niveau
        if level == 'facile':
            self.speed = PADDLE_MAX_SPEED * 0.5
            self.anticipation = 0.15
        elif level == 'moyen':
            self.speed = PADDLE_MAX_SPEED * 0.7
            self.anticipation = 0.25
        else:  # difficile
            self.speed = PADDLE_MAX_SPEED * 0.95
            self.anticipation = 0.35

    def update(self, puck, dt):
        target = puck.pos + puck.vel * self.anticipation
        target.y = clamp(target.y, self.pad.radius, HEIGHT // 2 - 40)
        target.x = clamp(target.x, self.pad.radius, WIDTH - self.pad.radius)
        move = target - self.pad.pos
        if move.length() > 0:
            step = move.normalize() * self.speed * dt
            if step.length() > move.length():
                step = move
            self.pad.pos += step

class Obstacle:
    def __init__(self, pos, radius=20):
        self.pos = Vector2(pos)
        self.radius = radius
        self.color = GRAY

    def draw(self, surf):
        pygame.draw.circle(surf, BLACK, self.pos, self.radius + 2)
        pygame.draw.circle(surf, self.color, self.pos, self.radius)

    def collide(self, puck):
        n = puck.pos - self.pos
        d = n.length()
        if d == 0:
            n = Vector2(1, 0)
            d = 0.1
        overlap = self.radius + puck.radius - d
        if overlap > 0:
            n = n.normalize()
            puck.pos += n * overlap
            vn = puck.vel.dot(n)
            puck.vel -= (1 + PUCK_RESTITUTION) * vn * n
            puck.vel.rotate_ip(random.uniform(-15, 15))  # spin aléatoire

# --- COLLISIONS ---

def circle_collision(puck, pad):
    n = puck.pos - pad.pos
    d = n.length()
    if d == 0:
        n = Vector2(1, 0)
        d = 0.1
    overlap = pad.radius + puck.radius - d
    if overlap > 0:
        n = n.normalize()
        puck.pos += n * overlap
        vrel = puck.vel - pad.vel
        vn = vrel.dot(n)
        j = -(1 + PUCK_RESTITUTION) * vn
        j /= (1 / PUCK_MASS + 1 / PADDLE_MASS)
        impulse = j * n
        puck.vel += impulse / PUCK_MASS

def wall_collisions(puck):
    if puck.pos.x < puck.radius:
        puck.pos.x = puck.radius
        puck.vel.x *= -PUCK_RESTITUTION
    if puck.pos.x > WIDTH - puck.radius:
        puck.pos.x = WIDTH - puck.radius
        puck.vel.x *= -PUCK_RESTITUTION

    gl = (WIDTH - GOAL_WIDTH) / 2
    gr = (WIDTH + GOAL_WIDTH) / 2
    if puck.pos.y < puck.radius:
        if not (gl <= puck.pos.x <= gr):
            puck.pos.y = puck.radius
            puck.vel.y *= -PUCK_RESTITUTION
    if puck.pos.y > HEIGHT - puck.radius:
        if not (gl <= puck.pos.x <= gr):
            puck.pos.y = HEIGHT - puck.radius
            puck.vel.y *= -PUCK_RESTITUTION

# --- TABLE ---

def draw_table():
    screen.fill(ICE)
    # Ligne centrale
    pygame.draw.line(screen, GRAY, (0, HEIGHT // 2), (WIDTH, HEIGHT // 2), 3)
    # Zones de but
    gl = (WIDTH - GOAL_WIDTH) // 2
    gr = (WIDTH + GOAL_WIDTH) // 2
    pygame.draw.rect(screen, ICE, (gl, 0, GOAL_WIDTH, GOAL_DEPTH))
    pygame.draw.rect(screen, ICE, (gl, HEIGHT - GOAL_DEPTH, GOAL_WIDTH, GOAL_DEPTH))
    # Cercle central
    pygame.draw.circle(screen, GRAY, (WIDTH // 2, HEIGHT // 2), 55, 2)
    # Bordures avec trous pour buts
    border_thick = 6
    corner_radius = 20
    pygame.draw.line(screen, GRAY, (0,0), (gl,0), border_thick)
    pygame.draw.line(screen, GRAY, (gr,0), (WIDTH,0), border_thick)
    pygame.draw.line(screen, GRAY, (0,HEIGHT), (gl,HEIGHT), border_thick)
    pygame.draw.line(screen, GRAY, (gr,HEIGHT), (WIDTH,HEIGHT), border_thick)
    pygame.draw.line(screen, GRAY, (0,0), (0,HEIGHT), border_thick)
    pygame.draw.line(screen, GRAY, (WIDTH,0), (WIDTH,HEIGHT), border_thick)
    # coins arrondis
    pygame.draw.circle(screen, GRAY, (corner_radius, corner_radius), corner_radius, border_thick)
    pygame.draw.circle(screen, GRAY, (WIDTH-corner_radius, corner_radius), corner_radius, border_thick)
    pygame.draw.circle(screen, GRAY, (corner_radius, HEIGHT-corner_radius), corner_radius, border_thick)
    pygame.draw.circle(screen, GRAY, (WIDTH-corner_radius, HEIGHT-corner_radius), corner_radius, border_thick)

# --- MENU ---

def menu():
    mode = None
    bot_level = 'moyen'
    while True:
        screen.fill((30,30,40))
        title = titlefont.render("AIR HOCKEY", True, WHITE)
        screen.blit(title, (WIDTH//2 - title.get_width()//2, 120))
        btn1 = pygame.Rect(WIDTH//2 - 140, 300, 280, 70)
        btn2 = pygame.Rect(WIDTH//2 - 140, 420, 280, 70)
        pygame.draw.rect(screen, BLUE, btn1)
        pygame.draw.rect(screen, RED, btn2)
        t1 = bigfont.render("1 Joueur (BOT)", True, WHITE)
        t2 = bigfont.render("2 Joueurs", True, WHITE)
        screen.blit(t1, (btn1.x+22, btn1.y+18))
        screen.blit(t2, (btn2.x+50, btn2.y+18))
        pygame.display.flip()
        for e in pygame.event.get():
            if e.type == pygame.QUIT: sys.exit()
            if e.type == pygame.MOUSEBUTTONDOWN:
                x, y = pygame.mouse.get_pos()
                if btn1.collidepoint(x,y):
                    mode = 1
                elif btn2.collidepoint(x,y):
                    mode = 2
                if mode == 1:
                    # Choix du niveau
                    choosing = True
                    while choosing:
                        screen.fill((30,30,40))
                        screen.blit(title, (WIDTH//2 - title.get_width()//2, 120))
                        btn_f = pygame.Rect(WIDTH//2 - 140, 300, 280, 50)
                        btn_m = pygame.Rect(WIDTH//2 - 140, 370, 280, 50)
                        btn_d = pygame.Rect(WIDTH//2 - 140, 440, 280, 50)
                        pygame.draw.rect(screen, GRAY, btn_f)
                        pygame.draw.rect(screen, GRAY, btn_m)
                        pygame.draw.rect(screen, GRAY, btn_d)
                        screen.blit(bigfont.render("Facile", True, WHITE), (btn_f.x+80, btn_f.y+10))
                        screen.blit(bigfont.render("Moyen", True, WHITE), (btn_m.x+80, btn_m.y+10))
                        screen.blit(bigfont.render("Difficile", True, WHITE), (btn_d.x+40, btn_d.y+10))
                        pygame.display.flip()
                        for ev in pygame.event.get():
                            if ev.type == pygame.QUIT: sys.exit()
                            if ev.type == pygame.MOUSEBUTTONDOWN:
                                mx,my = pygame.mouse.get_pos()
                                if btn_f.collidepoint(mx,my): bot_level='facile'; choosing=False
                                if btn_m.collidepoint(mx,my): bot_level='moyen'; choosing=False
                                if btn_d.collidepoint(mx,my): bot_level='difficile'; choosing=False
                return mode, bot_level

# --- GAME ---

def main():
    mode, bot_level = menu()
    puck = Puck((WIDTH//2, HEIGHT//2))
    player = Paddle((WIDTH//2, HEIGHT-140), BLUE)
    enemy = Paddle((WIDTH//2, 140), RED)
    ai = AI(enemy, bot_level) if mode==1 else None
    score_p, score_e = 0,0

    # Obstacles
    obstacles = []
    OBSTACLE_SPAWN_INTERVAL = 5.0
    last_spawn = 0

    running = True
    while running:
        dt = clock.tick(FPS)/1000
        for e in pygame.event.get():
            if e.type == pygame.QUIT: running=False

        mx,my = pygame.mouse.get_pos()
        target = Vector2(clamp(mx, player.radius, WIDTH-player.radius),
                         clamp(my, HEIGHT//2+30, HEIGHT-player.radius))
        move = target - player.pos
        if move.length() > 0:
            step = move.normalize() * PADDLE_MAX_SPEED * dt
            if step.length() > move.length(): step = move
            player.pos += step
        player.update_vel(dt)

        if mode==2:
            keys = pygame.key.get_pressed()
            speed = 450*dt
            if keys[pygame.K_a]: enemy.pos.x -= speed
            if keys[pygame.K_d]: enemy.pos.x += speed
            if keys[pygame.K_w]: enemy.pos.y -= speed
            if keys[pygame.K_s]: enemy.pos.y += speed
            enemy.pos.x = clamp(enemy.pos.x, enemy.radius, WIDTH-enemy.radius)
            enemy.pos.y = clamp(enemy.pos.y, enemy.radius, HEIGHT//2-30)
            enemy.update_vel(dt)
        elif mode==1:
            ai.update(puck, dt)
            enemy.update_vel(dt)

        puck.update(dt)
        circle_collision(puck, player)
        circle_collision(puck, enemy)
        wall_collisions(puck)

        # Obstacles
        last_spawn += dt
        if last_spawn >= OBSTACLE_SPAWN_INTERVAL:
            if len(obstacles)<3:
                while True:
                    x=random.randint(50, WIDTH-50)
                    y=random.randint(100, HEIGHT-100)
                    gl=(WIDTH-GOAL_WIDTH)/2
                    gr=(WIDTH+GOAL_WIDTH)/2
                    if not(gl<=x<=gr and (y<50 or y>HEIGHT-50)):
                        obstacles.append(Obstacle((x,y)))
                        break
            last_spawn = 0

        for obs in obstacles:
            obs.collide(puck)

        # Goals
        gl = (WIDTH - GOAL_WIDTH)/2
        gr = (WIDTH + GOAL_WIDTH)/2
        if puck.pos.y < -PUCK_RADIUS and gl <= puck.pos.x <= gr:
            score_p += 1
            puck = Puck((WIDTH//2, HEIGHT//2))
        if puck.pos.y > HEIGHT + PUCK_RADIUS and gl <= puck.pos.x <= gr:
            score_e += 1
            puck = Puck((WIDTH//2, HEIGHT//2))

        draw_table()
        for obs in obstacles: obs.draw(screen)
        puck.draw(screen)
        player.draw(screen)
        enemy.draw(screen)

        s1 = bigfont.render(str(score_p), True, BLUE)
        s2 = bigfont.render(str(score_e), True, RED)
        screen.blit(s1, (WIDTH//2-80, HEIGHT//2-25))
        screen.blit(s2, (WIDTH//2+55, HEIGHT//2-25))

        pygame.display.flip()
    pygame.quit()
    sys.exit()

if __name__=="__main__":
    main()

