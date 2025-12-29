import pygame
import sys
import random
import cv2
import mediapipe as mp
import time

# ===========================
# Mediapipe Hand Detection
# ===========================
mp_hands = mp.solutions.hands
hands = mp_hands.Hands(
    max_num_hands=1,
    model_complexity=0,
    min_detection_confidence=0.6,
    min_tracking_confidence=0.5
)

cap = cv2.VideoCapture(0)


def get_finger_position():
    ret, frame = cap.read()
    if not ret:
        return None

    frame = cv2.flip(frame, 1)
    frameRGB = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    results = hands.process(frameRGB)

    if results.multi_hand_landmarks:
        return results.multi_hand_landmarks[0].landmark[8].y  # index finger Y

    return None


# ===========================
# Pygame Setup
# ===========================
pygame.init()
WIDTH, HEIGHT = 400, 600
win = pygame.display.set_mode((WIDTH, HEIGHT))
clock = pygame.time.Clock()
FPS = 60

GROUND_HEIGHT = 80
high_score = 0

# ===========================
# Load Background Image
# ===========================
bg = pygame.image.load("bg.png").convert()
bg = pygame.transform.scale(bg, (WIDTH, HEIGHT))
bg_x1 = 0
bg_x2 = WIDTH


# ===========================
# Load Bird Image
# ===========================
try:
    bird_img = pygame.image.load("bird.png").convert_alpha()
    bird_img = pygame.transform.scale(bird_img, (50, 40))
    BIRD_IMG_AVAILABLE = True
except:
    BIRD_IMG_AVAILABLE = False
    bird_img = None
    print("⚠ bird.png not found — using circle bird.")


# ===========================
# Bird Class
# ===========================
class Bird:
    def __init__(self):
        self.x = 80
        self.y = HEIGHT // 2
        self.vel = 0
        self.radius = 20

    def update(self, finger_y):
        if finger_y is not None:
            target = finger_y * HEIGHT
            diff = target - self.y
            self.vel = diff * 0.12   # smoother movement
            self.y += self.vel

        self.y = max(0, min(self.y, HEIGHT - GROUND_HEIGHT))

    def draw(self, win):
        if BIRD_IMG_AVAILABLE:
            rotated = pygame.transform.rotate(bird_img, -self.vel * 2)
            win.blit(rotated, (self.x - rotated.get_width() // 2,
                               self.y - rotated.get_height() // 2))
        else:
            pygame.draw.circle(win, (255, 200, 0),
                               (int(self.x), int(self.y)), self.radius)


# ===========================
# Pipe Class
# ===========================
class Pipe:
    def __init__(self, speed=3, gap=180):
        self.x = WIDTH
        self.width = 60
        self.speed = speed
        self.gap = gap

        self.height = random.randint(80, HEIGHT - GROUND_HEIGHT - self.gap - 50)
        self.top = self.height
        self.bottom = self.height + self.gap

    def move(self):
        self.x -= self.speed

    def draw(self, win):
        pygame.draw.rect(win, (0, 200, 0), (self.x, 0, self.width, self.top))
        pygame.draw.rect(win, (0, 200, 0),
                         (self.x, self.bottom, self.width,
                          HEIGHT - self.bottom - GROUND_HEIGHT))

    def collide(self, bird):
        bx, by, r = bird.x, bird.y, bird.radius

        if bx + r > self.x and bx - r < self.x + self.width:
            if by - r < self.top or by + r > self.bottom:
                return True
        return False


# ===========================
# Background Moving
# ===========================
def draw_background():
    global bg_x1, bg_x2

    speed = 1

    win.blit(bg, (bg_x1, 0))
    win.blit(bg, (bg_x2, 0))

    bg_x1 -= speed
    bg_x2 -= speed

    if bg_x1 <= -WIDTH:
        bg_x1 = WIDTH
    if bg_x2 <= -WIDTH:
        bg_x2 = WIDTH


# ===========================
# Main Game Loop
# ===========================
def game():
    global high_score

    bird = Bird()
    pipes = [Pipe(speed=3, gap=180)]

    score = 0
    pipe_speed = 3
    pipe_gap = 180
    pipe_timer = 0
    difficulty_timer = 0

    # Start screen message
    font_big = pygame.font.SysFont("Arial", 60, bold=True)
    start_time = time.time()
    while time.time() - start_time < 2:
        draw_background()
        text = font_big.render("Let's Go!!!!!", True, (0, 0, 0))
        win.blit(text, (WIDTH//2 - text.get_width()//2,
                        HEIGHT//2 - text.get_height()//2))
        pygame.display.update()
        clock.tick(FPS)

    running = True
    while running:
        clock.tick(FPS)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                cap.release()
                pygame.quit()
                sys.exit()

        # Update bird (gesture control)
        finger_y = get_finger_position()
        bird.update(finger_y)

        # Increasing difficulty
        difficulty_timer += 1
        if difficulty_timer > FPS * 15:
            pipe_speed += 0.5
            pipe_gap = max(120, pipe_gap - 10)
            difficulty_timer = 0

        # Spawn pipes
        pipe_timer += 1
        if pipe_timer > FPS * 2:
            pipes.append(Pipe(speed=pipe_speed, gap=pipe_gap))
            pipe_timer = 0

        # Move pipes & collision
        remove = []
        for p in pipes:
            p.move()

            if p.collide(bird):
                high_score = max(high_score, score)
                show_game_over(score, high_score)
                return game()

            if p.x + p.width < 0:
                remove.append(p)
                score += 1

        for r in remove:
            pipes.remove(r)

        # Draw everything
        draw_background()
        for p in pipes:
            p.draw(win)
        bird.draw(win)

        # Draw score
        font = pygame.font.SysFont("Arial", 36, bold=True)
        score_text = font.render(str(score), True, (0, 0, 0))
        win.blit(score_text, (WIDTH//2 - score_text.get_width()//2, 20))

        pygame.display.update()


# ===========================
# GAME OVER SCREEN
# ===========================
def show_game_over(score, high_score):
    font_big = pygame.font.SysFont("Arial", 50, bold=True)
    font_small = pygame.font.SysFont("Arial", 36, bold=True)

    draw_background()
    text1 = font_big.render("GAME OVER!", True, (255, 0, 0))
    text2 = font_small.render(f"Score: {score}", True, (0, 0, 0))
    text3 = font_small.render(f"High Score: {high_score}", True, (0, 0, 0))

    win.blit(text1, (WIDTH//2 - text1.get_width()//2, HEIGHT//2 - 80))
    win.blit(text2, (WIDTH//2 - text2.get_width()//2, HEIGHT//2))
    win.blit(text3, (WIDTH//2 - text3.get_width()//2, HEIGHT//2 + 50))

    pygame.display.update()
    time.sleep(3)


# ===========================
# START GAME
# ===========================
game()
