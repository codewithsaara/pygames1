import pygame
import sys
import random
import os

# Initialize pygame and mixer for sound
# IMPORTANT: These lines are correct and MUST stay at the top.
pygame.init()
pygame.mixer.init()

# Game constants (UNTOUCHED)
WIDTH, HEIGHT = 800, 600
BALL_RADIUS = 15
PADDLE_WIDTH, PADDLE_HEIGHT = 100, 15
FPS = 60
BACKGROUND_COLOR = (10, 20, 40)
BALL_COLOR = (255, 105, 97)
PADDLE_COLOR = (86, 207, 225)
TEXT_COLOR = (255, 255, 255)
BRICK_ROWS = 5
BRICK_COLS = 10
BRICK_WIDTH = 70
BRICK_HEIGHT = 25
BRICK_GAP = 5
BRICK_COLORS = [
    (255, 89, 94),  # Red
    (255, 202, 58), # Yellow
    (138, 201, 38), # Green
    (25, 130, 196), # Blue
    (106, 76, 147)  # Purple
]

# Set up the game window
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Simple Ball Bouncing Game with Sound Effects")
clock = pygame.time.Clock()

# Font setup
font = pygame.font.SysFont(None, 36)
large_font = pygame.font.SysFont(None, 72)

# Sound setup class (FIXED)
class SoundManager:
    def __init__(self):
        self.muted = False  # Track mute state
        # We only need one sound object for all collisions
        self.tick_sound = self.load_sound_file("tick.mp3")
        # For simplicity, other sounds (win, game_over) will also use the tick sound,
        # or you can load other MP3s here if available (e.g., win.mp3)
        self.sounds = {
            "wall": self.tick_sound,
            "paddle": self.tick_sound,
            "brick": self.tick_sound,
            "lose_life": self.tick_sound, 
            # Fallback to a silent sound if you do not have specific files
            "win": self.load_sound_file("explosion.mp3", silent_fallback=True),
            "game_over": self.load_sound_file("explosion.mp3", silent_fallback=True),
        }
    
    def load_sound_file(self, filename, silent_fallback=False):
        """Attempts to load a sound file, returning a silent sound on failure."""
        sound_path = os.path.join(os.path.dirname(sys.argv[0]), filename)
        
        try:
            # Try to load existing sound file
            sound = pygame.mixer.Sound(sound_path)
            sound.set_volume(0.7) # Set a default volume
            print(f"✅ Loaded sound file: {filename}")
            return sound
        except pygame.error as e:
            if filename == "tick.mp3" or not silent_fallback:
                 # Only print a warning for tick.mp3, as it's the required core sound
                print(f"❌ Could not load sound file: '{filename}'. Using a silent fallback.")
            
            # Return a silent sound as last resort
            # This is created from a buffer of 2 zero bytes (minimum required)
            return pygame.mixer.Sound(buffer=bytes(4))
    
    def play(self, sound_name):
        """Play a sound by name"""
        if not self.muted and sound_name in self.sounds and self.sounds[sound_name] is not None:
            self.sounds[sound_name].play()
    
    def toggle_mute(self):
        """Toggle mute on/off"""
        self.muted = not self.muted
    
    def is_muted(self):
        """Return current mute state"""
        return self.muted
    
    def stop_all(self):
        """Stop all currently playing sounds"""
        pygame.mixer.stop()


# --- Ball, Paddle, Brick, and Game Classes ---

class Ball:
    def __init__(self, sound_manager):
        self.sound_manager = sound_manager
        self.reset()
        
    def reset(self):
        self.x = WIDTH // 2
        self.y = HEIGHT // 2
        self.radius = BALL_RADIUS
        self.dx = random.choice([-4, -3, 3, 4])
        self.dy = -4
        self.color = BALL_COLOR
        
    def move(self):
        self.x += self.dx
        self.y += self.dy
        
        # Bounce off walls
        if self.x <= self.radius or self.x >= WIDTH - self.radius:
            self.dx = -self.dx
            # Plays the sound defined for "wall" (which is now tick.mp3)
            self.sound_manager.play("wall") 
            return True
            
        # Bounce off ceiling
        if self.y <= self.radius:
            self.dy = -self.dy
            # Plays the sound defined for "wall" (which is now tick.mp3)
            self.sound_manager.play("wall") 
            return True
            
        return False
    
    def draw(self):
        pygame.draw.circle(screen, self.color, (int(self.x), int(self.y)), self.radius)
        pygame.draw.circle(screen, (255, 255, 255), (int(self.x) - 5, int(self.y) - 5), 5)

class Paddle:
    def __init__(self):
        self.width = PADDLE_WIDTH
        self.height = PADDLE_HEIGHT
        self.x = WIDTH // 2 - self.width // 2
        self.y = HEIGHT - 50
        self.color = PADDLE_COLOR
        self.speed = 8
        
    def move(self, direction):
        if direction == "left" and self.x > 0:
            self.x -= self.speed
        if direction == "right" and self.x < WIDTH - self.width:
            self.x += self.speed
            
    def draw(self):
        pygame.draw.rect(screen, self.color, (self.x, self.y, self.width, self.height), border_radius=8)
        pygame.draw.rect(screen, (200, 240, 255), (self.x, self.y, self.width, 5), border_radius=8)

class Brick:
    def __init__(self, x, y, color):
        self.x = x
        self.y = y
        self.width = BRICK_WIDTH
        self.height = BRICK_HEIGHT
        self.color = color
        self.visible = True
        
    def draw(self):
        if self.visible:
            pygame.draw.rect(screen, self.color, (self.x, self.y, self.width, self.height), border_radius=4)
            pygame.draw.rect(screen, (255, 255, 255), (self.x, self.y, self.width, self.height), 2, border_radius=4)


class Game:
    def __init__(self):
        self.sound_manager = SoundManager()
        self.ball = Ball(self.sound_manager)
        self.paddle = Paddle()
        self.bricks = []
        self.score = 0
        self.lives = 3
        self.game_state = "start"  # start, playing, game_over, win
        self.last_hit_time = 0 
        self.create_bricks()
        
    def create_bricks(self):
        self.bricks = []
        for row in range(BRICK_ROWS):
            for col in range(BRICK_COLS):
                brick_x = col * (BRICK_WIDTH + BRICK_GAP) + BRICK_GAP
                brick_y = row * (BRICK_HEIGHT + BRICK_GAP) + 50
                color = BRICK_COLORS[row % len(BRICK_COLORS)]
                self.bricks.append(Brick(brick_x, brick_y, color))
    
    def handle_collisions(self):
        current_time = pygame.time.get_ticks()
        
        # Check collision with paddle
        if (self.ball.y + self.ball.radius >= self.paddle.y and 
            self.ball.y - self.ball.radius <= self.paddle.y + self.paddle.height and
            self.ball.x >= self.paddle.x and self.ball.x <= self.paddle.x + self.paddle.width):
            
            paddle_center = self.paddle.x + self.paddle.width / 2
            hit_pos = (self.ball.x - paddle_center) / (self.paddle.width / 2)
            self.ball.dx = hit_pos * 5  
            self.ball.dy = -abs(self.ball.dy)  
            
            # Play paddle sound (which is tick.mp3)
            if current_time - self.last_hit_time > 100:  
                self.sound_manager.play("paddle")
                self.last_hit_time = current_time
            return True
            
        # Check collision with bricks
        for brick in self.bricks:
            if brick.visible:
                if (self.ball.x + self.ball.radius >= brick.x and 
                    self.ball.x - self.ball.radius <= brick.x + brick.width and
                    self.ball.y + self.ball.radius >= brick.y and 
                    self.ball.y - self.ball.radius <= brick.y + brick.height):
                    
                    brick.visible = False
                    self.score += 10
                    
                    # Determine bounce direction
                    if (self.ball.x < brick.x or self.ball.x > brick.x + brick.width):
                        self.ball.dx = -self.ball.dx
                    else:
                        self.ball.dy = -self.ball.dy
                    
                    # Play brick sound (which is tick.mp3)
                    if current_time - self.last_hit_time > 50:  
                        self.sound_manager.play("brick")
                        self.last_hit_time = current_time
                    return True
        return False
    
    def update(self):
        if self.game_state == "playing":
            self.ball.move()
            self.handle_collisions()
            
            # Check if ball fell off the bottom
            if self.ball.y > HEIGHT:
                self.lives -= 1
                self.sound_manager.play("lose_life")
                if self.lives > 0:
                    self.ball.reset()
                else:
                    self.sound_manager.play("game_over")
                    self.game_state = "game_over"
            
            # Check if all bricks are destroyed
            if all(not brick.visible for brick in self.bricks):
                self.sound_manager.play("win")
                self.game_state = "win"
    
    def draw(self):
        # Draw background
        screen.fill(BACKGROUND_COLOR)
        
        # Draw stars in the background
        for i in range(100):
            x = random.randint(0, WIDTH)
            y = random.randint(0, HEIGHT)
            pygame.draw.circle(screen, (255, 255, 255), (x, y), 1)
        
        # Draw game objects
        self.paddle.draw()
        self.ball.draw()
        
        # Draw bricks
        for brick in self.bricks:
            brick.draw()
        
        # Draw UI elements
        score_text = font.render(f"Score: {self.score}", True, TEXT_COLOR)
        lives_text = font.render(f"Lives: {self.lives}", True, TEXT_COLOR)
        screen.blit(score_text, (10, 10))
        screen.blit(lives_text, (WIDTH - 120, 10))
        
        # Draw sound indicator (FIXED)
        sound_status = "OFF" if self.sound_manager.is_muted() else "ON"
        sound_color = (255, 89, 94) if self.sound_manager.is_muted() else (138, 201, 38)
        sound_text = font.render(f"Sound: {sound_status} (M to toggle)", True, sound_color)
        screen.blit(sound_text, (WIDTH // 2 - sound_text.get_width() // 2, 10))
        
        # Draw game state messages
        if self.game_state == "start":
            title_text = large_font.render("BALL BOUNCER", True, (255, 202, 58))
            instruction_text = font.render("Press SPACE to Start", True, TEXT_COLOR)
            controls_text = font.render("Use LEFT and RIGHT arrows to move", True, TEXT_COLOR)
            sound_info = font.render("Game features collision sound effects!", True, (86, 207, 225))
            
            screen.blit(title_text, (WIDTH//2 - title_text.get_width()//2, HEIGHT//2 - 100))
            screen.blit(instruction_text, (WIDTH//2 - instruction_text.get_width()//2, HEIGHT//2 - 20))
            screen.blit(controls_text, (WIDTH//2 - controls_text.get_width()//2, HEIGHT//2 + 20))
            screen.blit(sound_info, (WIDTH//2 - sound_info.get_width()//2, HEIGHT//2 + 60))
            
        elif self.game_state == "game_over":
            game_over_text = large_font.render("GAME OVER", True, (255, 89, 94))
            score_text = font.render(f"Final Score: {self.score}", True, TEXT_COLOR)
            restart_text = font.render("Press R to Restart", True, TEXT_COLOR)
            
            screen.blit(game_over_text, (WIDTH//2 - game_over_text.get_width()//2, HEIGHT//2 - 60))
            screen.blit(score_text, (WIDTH//2 - score_text.get_width()//2, HEIGHT//2 + 20))
            screen.blit(restart_text, (WIDTH//2 - restart_text.get_width()//2, HEIGHT//2 + 70))
            
        elif self.game_state == "win":
            win_text = large_font.render("YOU WIN!", True, (138, 201, 38))
            score_text = font.render(f"Final Score: {self.score}", True, TEXT_COLOR)
            restart_text = font.render("Press R to Restart", True, TEXT_COLOR)
            
            screen.blit(win_text, (WIDTH//2 - win_text.get_width()//2, HEIGHT//2 - 60))
            screen.blit(score_text, (WIDTH//2 - score_text.get_width()//2, HEIGHT//2 + 20))
            screen.blit(restart_text, (WIDTH//2 - restart_text.get_width()//2, HEIGHT//2 + 70))
    
    def restart(self):
        self.ball.reset()
        self.paddle = Paddle()
        self.create_bricks()
        self.score = 0
        self.lives = 3
        self.game_state = "start"

def main():
    game = Game()
    
    # Main game loop
    running = True
    while running:
        # Handle events
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
                
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_SPACE and game.game_state == "start":
                    game.game_state = "playing"
                if event.key == pygame.K_r and (game.game_state == "game_over" or game.game_state == "win"):
                    game.restart()
                if event.key == pygame.K_ESCAPE:
                    running = False
                # Toggle sound effects (FIXED)
                if event.key == pygame.K_m:
                    game.sound_manager.toggle_mute()
        
        # Handle continuous key presses for paddle movement
        if game.game_state == "playing":
            keys = pygame.key.get_pressed()
            if keys[pygame.K_LEFT]:
                game.paddle.move("left")
            if keys[pygame.K_RIGHT]:
                game.paddle.move("right")
        
        # Update game state
        game.update()
        
        # Draw everything
        game.draw()
        
        # Update display
        pygame.display.flip()
        
        # Control game speed
        clock.tick(FPS)
    
    pygame.quit()
    sys.exit()

if __name__ == "__main__":
    main()