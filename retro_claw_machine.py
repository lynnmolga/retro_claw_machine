import pygame
import sys
import random


SCREEN_WIDTH = 800
SCREEN_HEIGHT = 600
WHITE = (255, 255, 255)
GRAY = (100, 100, 100)
RED = (200, 0, 0)
GREEN = (0, 200, 0)
LINE_OFFSET_Y = 133
LINE_REST_SEGMENTS = 0     
LINE_DROP_Y = 230          
LEFT_BOUND = 200
RIGHT_BOUND = 560
GRAB_SUCCESS_PROBABILITY = 0.7


def load_and_resize_images(image_paths_and_sizes):
    images = {}
    for name, (path, size) in image_paths_and_sizes.items():
        try:
            image = pygame.image.load(path).convert_alpha()
            image = pygame.transform.scale(image, size)
            images[name] = image
        except Exception as e:
            print(f"Failed to load {path}: {e}")
    return images


# init
def init():
    pygame.init()
    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
    pygame.display.set_caption("Claw Machine Game")
    clock = pygame.time.Clock()
    return screen, clock


# game state 
def create_initial_state(plush_imgs, claw_img):
    toys = []

    #all plushies appear at least once
    plush_pool = plush_imgs.copy()
    while len(plush_pool) < 10:
        plush_pool.append(random.choice(plush_imgs))
    random.shuffle(plush_pool)

    #generate toys using plush_pool
    for i in range(10):
        x = random.randint(230, 430)
        y = random.randint(245, 260)
        plush_img = plush_pool[i]
        toy_rect = plush_img.get_rect(topleft=(x, y))

        toys.append({
            "rect": toy_rect,
            "image": plush_img,
            "grabbed": False,
            "scored": False,
            "falling": False,
            "original_y": y
        })

    return {
        "claw": {
            "x": 400,
            "width": claw_img.get_width(),
            "height": claw_img.get_height(),
            "speed": 5,
            "drop_speed": 5,
            "initial_x": 400,
            "initial_y": 100,
            "max_drop": 30,
            "drop_timer": 0,
            "drop_delay": 6,  
            "state": "idle",
            "will_drop": False,
            "has_grabbed": False,
        },
        "toys": toys,
        "score": 0,
        "drop_zone": pygame.Rect(500, 300, 50, 30),
        "basket_pos": (475, 232),
    }


#input handle
def handle_input(state):
    claw = state["claw"]
    keys = pygame.key.get_pressed()

    if claw["state"] == "idle" and not claw["is_animating"]:
        if keys[pygame.K_LEFT] and claw["x"] > LEFT_BOUND:
            claw["x"] -= claw["speed"]
        if keys[pygame.K_RIGHT] and claw["x"] < RIGHT_BOUND - claw["width"]:
            claw["x"] += claw["speed"]

        if keys[pygame.K_SPACE]:
            claw["state"] = "dropping"
            claw["drop_timer"] = 0  


#game logic update
def update_state(state):
    claw = state["claw"]
    toys = state["toys"]
    drop_zone = state["drop_zone"]
    claw_y = get_claw_y(claw)
    grab_width = 7  
    grab_height = 15 
    claw_rect = pygame.Rect(
        claw["x"] + (claw["width"] - grab_width) // 2,
        claw_y + claw["height"] - grab_height,
        grab_width,
        grab_height
    )
    if claw["is_animating"]:
        claw["frame_timer"] += 1
        if claw["frame_timer"] >= claw["frame_delay"]:
            claw["frame_timer"] = 0
            if claw["animation_sequence"]:
                claw["animation"] = claw["animation_sequence"].pop(0)
            else:
                claw["is_animating"] = False
    elif claw["state"] == "dropping":
        max_segments = (LINE_DROP_Y - LINE_OFFSET_Y) // claw["line_img"].get_height()
        if claw["line_segments"] < max_segments:
            claw["drop_timer"] += 1
            if claw["drop_timer"] >= claw["drop_delay"]:
                claw["line_segments"] += 1
                claw["drop_timer"] = 0
        else:
            claw["state"] = "grabbing"
            claw["animation_sequence"] = [
                "open_little", "open", "open_little", "rest", "close_little", "close"
            ]
            claw["is_animating"] = True
    elif claw["state"] == "grabbing":
        if not claw["is_animating"]:
            claw["state"] = "holding"
    elif claw["state"] == "holding":
        if claw["line_segments"] > LINE_REST_SEGMENTS:
            claw["line_segments"] -= 1  
        else:
            claw["state"] = "moving_to_basket"
    elif claw["state"] == "moving_to_basket":
        basket_center = drop_zone.centerx - 30
        if abs(claw["x"] - basket_center) <= claw["speed"]:
            claw["x"] = basket_center
            claw["state"] = "releasing"
            claw["animation_sequence"] = ["close", "close_little", "rest"]
            claw["is_animating"] = True
        else:
            claw["x"] += claw["speed"] if claw["x"] < basket_center else -claw["speed"]
            if claw["will_drop"]:
                for toy in toys:
                    if toy["grabbed"]:
                        toy["grabbed"] = False
                        toy["falling"] = True
                        toy["rect"].centerx = claw["x"] + claw["width"] // 2
                        claw["will_drop"] = False  
                        state["channels"]["effects"].play(state["sounds"]["fall2"])
                        break
    elif claw["state"] == "releasing" and not claw["is_animating"]:
        for toy in toys:
            if toy["grabbed"]:
                toy["grabbed"] = False
                toy["falling"] = True
        claw["state"] = "returning"
    elif claw["state"] == "returning":
        claw["will_drop"] = False
        claw["has_grabbed"] = False
        if abs(claw["x"] - claw["initial_x"]) <= claw["speed"]:
            claw["x"] = claw["initial_x"]
            claw["state"] = "idle"
            claw["line_segments"] = LINE_REST_SEGMENTS
        elif claw["x"] < claw["initial_x"]:
            claw["x"] += claw["speed"]
        else:
            claw["x"] -= claw["speed"]
    if claw["state"] == "grabbing" and not claw["has_grabbed"]:
        for toy in toys:
            if not toy["grabbed"] and not toy["scored"]:
                toy_center_x = toy["rect"].centerx
                toy_top_y = toy["rect"].top

                if (abs(toy_center_x - claw_rect.centerx) <= 15 and
                        claw_rect.bottom >= toy_top_y >= claw_rect.top - 40):
                    toy["grabbed"] = True
                    claw["has_grabbed"] = True
                    claw["will_drop"] = random.random() > GRAB_SUCCESS_PROBABILITY
                    state["channels"]["effects"].play(state["sounds"]["pick_up"])
                    break

    claw_y = get_claw_y(claw) 
    claw_rect = pygame.Rect(claw["x"], claw_y, claw["width"], claw["height"])
    for toy in toys:
        if toy["grabbed"]:
            toy["rect"].centerx = claw_rect.centerx
            toy["rect"].top = claw_rect.bottom - 20
    for toy in toys:
        if toy["falling"]:
            toy["rect"].y += 7  
            if toy["rect"].y >= toy["original_y"]:
                toy["rect"].y = toy["original_y"]
                toy["falling"] = False
                toy["grabbed"] = False

            if drop_zone.colliderect(toy["rect"]):
                toy["falling"] = False
                toy["scored"] = True
                toy["grabbed"] = False
                state["score"] += 7
                pygame.mixer.Sound.play(state["sounds"]["win"])
                if state["score"] >= 70:
                    state["game_won"] = True

            elif toy["rect"].y >= toy["original_y"]:
                toy["rect"].y = toy["original_y"]
                toy["falling"] = False
                toy["grabbed"] = False

# drawing
def draw(screen, state, claw_frames, background_img, basket_img):
    screen.blit(background_img, (0, 0))

    claw = state["claw"]
    toys = state["toys"]
    drop_zone = state["drop_zone"]
    basket_pos = state["basket_pos"]
    line_img = claw["line_img"]
    screen.blit(basket_img, basket_pos)
    line_x = claw["x"] + claw["width"] // 2 - line_img.get_width() // 2
    for i in range(claw["line_segments"]):
        line_y = LINE_OFFSET_Y + i * line_img.get_height()
        screen.blit(line_img, (line_x, line_y))
    claw_frame_img = claw_frames[claw["animation"]]
    claw_y = get_claw_y(claw)
    screen.blit(claw_frame_img, (claw["x"], claw_y))
    for toy in sorted(toys, key=lambda t: t["rect"].y):
        if not toy.get("scored"):
            screen.blit(toy["image"], toy["rect"])
    font = pygame.font.SysFont(None, 36)
    score_text = font.render(f"Score: {state['score']}", True, (0, 0, 0))
    screen.blit(score_text, (20, 10))
    if state.get("game_won"):
        screen.blit(state["you_win_img"], (SCREEN_WIDTH // 2 - 300, SCREEN_HEIGHT // 2 - 125))

    pygame.display.flip()


def get_claw_y(claw):
    return LINE_OFFSET_Y + claw["line_segments"] * claw["line_img"].get_height()


def main():
    screen, clock = init()

    image_info = {
        "background": ("assets/background2.png", (800, 600)),
        "claw_rest": ("assets/claw_rest.png", (80, 80)),
        "claw_open_little": ("assets/claw_open_little.png", (80, 80)),
        "claw_open": ("assets/claw_open.png", (80, 80)),
        "claw_close_little": ("assets/claw_close_little.png", (80, 80)),
        "claw_close": ("assets/claw_close.png", (80, 80)),
        "line": ("assets/line.png", (80, 20)),
        "basket": ("assets/basket.png", (110, 110)),
        "bunny": ("assets/bunny.png", (70, 70)),
        "teddybear": ("assets/teddybear.png", (70, 70)),
        "penguin": ("assets/penguin.png", (70, 70)),
        "white": ("assets/white.png", (70, 70)),
        "piggy": ("assets/piggy.png", (70, 70)),
        "you_win": ("assets/you_win.png", (600, 250)),

    }

    assets = load_and_resize_images(image_info)
    pygame.mixer.init()
    sounds = {
        "background_music": "assets/background_music.mp3",
        "claw": pygame.mixer.Sound("assets/claw.mp3"),
        "win": pygame.mixer.Sound("assets/win.mp3"),
        "pick_up": pygame.mixer.Sound("assets/pick_up.mp3"),
        "fall": pygame.mixer.Sound("assets/fall.mp3"),
        "fall2": pygame.mixer.Sound("assets/fall2.mp3"),
    }

    pygame.mixer.music.load(sounds["background_music"])
    pygame.mixer.music.play(-1)

    background_img = assets["background"]
    line_img = assets["line"]
    basket_img = assets["basket"]

    plush_imgs = [
        assets["bunny"],
        assets["teddybear"],
        assets["penguin"],
        assets["white"],
        assets["piggy"]
    ]

    claw_frames = {
        "rest": assets["claw_rest"],
        "open_little": assets["claw_open_little"],
        "open": assets["claw_open"],
        "close_little": assets["claw_close_little"],
        "close": assets["claw_close"]
    }

    state = create_initial_state(plush_imgs, claw_frames["rest"])
    channels = {
        "effects": pygame.mixer.Channel(1)
    }
    state["channels"] = channels
    state["sounds"] = sounds
    you_win_img = assets["you_win"]
    state["you_win_img"] = you_win_img
    state["game_won"] = False
    state["claw"].update({
        "animation": "rest",
        "frame_timer": 0,
        "frame_delay": 6,
        "animation_sequence": [],
        "is_animating": False,
        "line_segments": 0,
        "line_img": line_img
    })

    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

        handle_input(state)
        update_state(state)
        draw(screen, state, claw_frames, background_img, basket_img)

        clock.tick(60)

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()
