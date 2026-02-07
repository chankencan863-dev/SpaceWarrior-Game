import pygame
import random
import sys

# --- 1. INISIALISASI ---
pygame.init()
pygame.mixer.init()

info = pygame.display.Info()
WIDTH, HEIGHT = info.current_w, info.current_h
screen = pygame.display.set_mode((WIDTH, HEIGHT))
clock = pygame.time.Clock()

# --- 2. LOAD ASSETS ---
def load_img(name, size):
    try:
        img = pygame.image.load(name).convert_alpha()
        return pygame.transform.scale(img, size)
    except:
        surf = pygame.Surface(size)
        surf.fill((random.randint(50,255), 50, 200))
        return surf

img_player = load_img("karakter.png", (120, 120))
img_boss = load_img("bos1.png", (350, 200))
img_powerup = load_img("powerup.png", (70, 70))
imgs_enemy = [load_img(f"enemi{i}.png", (90, 90)) for i in range(1, 4)]

try:
    pygame.mixer.music.load("musik_latar.mp3")
    pygame.mixer.music.play(-1)
    snd_explode = pygame.mixer.Sound("ledakan.mp3")
    snd_shield = pygame.mixer.Sound("powerup_shield.mp3")
    snd_rapid = pygame.mixer.Sound("powerup_rapid.mp3")
    snd_rankup = pygame.mixer.Sound("rank_up.mp3")
except:
    snd_explode = snd_shield = snd_rapid = snd_rankup = None

font_s = pygame.font.SysFont("Arial", 40)
font_b = pygame.font.SysFont("Arial", 100, bold=True)

# --- 3. LOGIKA RANKING ---
def get_rank_info(skor):
    if skor >= 800: return "MYTHIC", (0, 255, 255), (0, 255, 255)
    elif skor >= 400: return "LEGEND", (255, 140, 0), (255, 69, 0)
    elif skor >= 200: return "EPIC", (160, 32, 240), (200, 50, 255)
    elif skor >= 100: return "GRANDMASTER", (0, 255, 127), (50, 205, 50)
    elif skor >= 50: return "MASTER", (255, 215, 0), (255, 255, 0)
    elif skor >= 20: return "ELITE", (192, 192, 192), (220, 220, 220)
    else: return "WARRIOR", (150, 150, 150), (255, 255, 255)

def spawn_enemies(count):
    return [{"rect": pygame.Rect(random.randint(0, WIDTH-90), random.randint(-HEIGHT, 0), 90, 90), 
             "speed": random.randint(7, 12), "type": random.randint(0, 2)} for _ in range(count)]

# --- 4. RESET GAME ---
def reset_game():
    return {
        "pos": pygame.Vector2(WIDTH//2 - 60, HEIGHT - 250),
        "target_pos": pygame.Vector2(WIDTH//2 - 60, HEIGHT - 250),
        "smooth_speed": 0.2, # Sedikit lebih responsif
        "hp": 3, "skor": 0, "bullets": [],
        "enemies": spawn_enemies(6),
        "powerups": [], 
        "stars": [[random.randint(0, WIDTH), random.randint(0, HEIGHT)] for _ in range(50)],
        "boss_active": False, "boss_hp": 0, "boss_max_hp": 1,
        "boss_rect": pygame.Rect(WIDTH//2-175, -250, 350, 200),
        "rank": "WARRIOR", "rank_timer": 0, "shield": False, "rapid": 0, "state": "PLAY",
        "last_boss_score": 0
    }

g = reset_game()

# --- 5. LOOP UTAMA ---
while True:
    screen.fill((5, 5, 25))
    clock.tick(60)
    
    # Ambil posisi mouse/jari setiap frame untuk pergerakan
    mx, my = pygame.mouse.get_pos()
    
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            pygame.quit(); sys.exit()
        
        # MENEMBAK: Sekarang menembak dengan klik/sentuhan di mana saja
        if event.type == pygame.MOUSEBUTTONDOWN and g["state"] == "PLAY":
            r_now, _, _ = get_rank_info(g["skor"])
            loops = 2 if g["rapid"] > 0 else 1
            for _ in range(loops):
                if r_now == "MYTHIC":
                    for vx in [-5, 0, 5]: g["bullets"].append({"r": pygame.Rect(g["pos"].x+55, g["pos"].y, 10, 30), "vx": vx})
                elif r_now in ["GRANDMASTER", "EPIC", "LEGEND"]:
                    g["bullets"].append({"r": pygame.Rect(g["pos"].x+10, g["pos"].y, 10, 30), "vx": 0})
                    g["bullets"].append({"r": pygame.Rect(g["pos"].x+100, g["pos"].y, 10, 30), "vx": 0})
                else:
                    g["bullets"].append({"r": pygame.Rect(g["pos"].x+55, g["pos"].y, 10, 30), "vx": 0})

    if g["state"] == "PLAY":
        # Background Bintang
        for s in g["stars"]:
            s[1] += 4
            if s[1] > HEIGHT: s[1] = 0
            pygame.draw.circle(screen, (200, 200, 255), s, 1)

        # KONTROL PERGERAKAN (FULL SCREEN)
        if pygame.mouse.get_pressed()[0]:
            # Jari di layar -> Pesawat mengejar posisi jari
            g["target_pos"].x = mx - 60
            g["target_pos"].y = my - 160 # Offset -160 agar pesawat berada di ATAS jari (tidak tertutup)

        # Efek Smoothing (Lerp)
        g["pos"].x += (g["target_pos"].x - g["pos"].x) * g["smooth_speed"]
        g["pos"].y += (g["target_pos"].y - g["pos"].y) * g["smooth_speed"]

        # Pembatas Layar (Sekarang FULL WIDTH)
        g["pos"].x = max(0, min(WIDTH - 120, g["pos"].x))
        g["pos"].y = max(0, min(HEIGHT - 120, g["pos"].y))

        # Logika Rank & Timer
        curr_r, r_col, p_col = get_rank_info(g["skor"])
        if curr_r != g["rank"]: 
            g["rank"] = curr_r; g["rank_timer"] = 90
            if snd_rankup: snd_rankup.play()
        if g["rapid"] > 0: g["rapid"] -= 1

        # Spawn Powerup
        if random.randint(1, 650) == 1 and not g["boss_active"]:
            g["powerups"].append({"r": pygame.Rect(random.randint(0, WIDTH-70), -70, 70, 70), "t": random.choice(["SHIELD", "RAPID"])})

        # Update Peluru
        for b in g["bullets"][:]:
            b["r"].y -= 22; b["r"].x += b["vx"]
            if b["r"].y < 0: g["bullets"].remove(b)
            pygame.draw.rect(screen, (0, 255, 255), b["r"])

        p_rect = pygame.Rect(g["pos"].x, g["pos"].y, 120, 120)

        # Update Powerups
        for p in g["powerups"][:]:
            p["r"].y += 6
            screen.blit(img_powerup, p["r"])
            if p["r"].colliderect(p_rect):
                if p["t"] == "SHIELD": g["shield"] = True; (snd_shield.play() if snd_shield else None)
                else: g["rapid"] = 300; (snd_rapid.play() if snd_rapid else None)
                g["powerups"].remove(p)

        # Boss Trigger
        boss_milestones = [45, 95, 195, 395, 795]
        for m in boss_milestones:
            if g["skor"] >= m and g["last_boss_score"] < m:
                g["boss_active"] = True; g["last_boss_score"] = m; g["enemies"] = []
                g["boss_hp"] = 60 if m < 400 else 180
                g["boss_max_hp"] = g["boss_hp"]; g["boss_rect"].y = -250

        if g["boss_active"]:
            if g["boss_rect"].y < 150: g["boss_rect"].y += 2
            else: g["boss_rect"].x += 5 * (1 if (pygame.time.get_ticks()//1000)%2==0 else -1)
            screen.blit(img_boss, g["boss_rect"])
            pygame.draw.rect(screen, (255,0,0), (WIDTH//2-200, 40, (g["boss_hp"]/g["boss_max_hp"])*400, 15))
            for b in g["bullets"][:]:
                if g["boss_rect"].colliderect(b["r"]):
                    g["boss_hp"] -= 1; g["bullets"].remove(b)
                    if g["boss_hp"] <= 0: 
                        g["boss_active"] = False; g["skor"] += 40
                        g["enemies"] = spawn_enemies(10)
                        if snd_explode: snd_explode.play()
        else:
            if len(g["enemies"]) == 0: g["enemies"] = spawn_enemies(7 if g["skor"] < 150 else 12)
            for e in g["enemies"]:
                e["rect"].y += e["speed"]
                if e["rect"].y > HEIGHT:
                    e["rect"].x, e["rect"].y = random.randint(0, WIDTH-90), -100
                    e["type"] = random.randint(0, 2)
                screen.blit(imgs_enemy[e["type"]], e["rect"])
                
                if e["rect"].colliderect(p_rect):
                    if g["shield"]: g["shield"] = False
                    else: g["hp"] -= 1
                    e["rect"].y = -100
                    if g["hp"] <= 0: g["state"] = "GAMEOVER"
                
                for b in g["bullets"][:]:
                    if e["rect"].colliderect(b["r"]):
                        if snd_explode: snd_explode.play()
                        g["skor"] += 1; g["bullets"].remove(b)
                        e["rect"].y = -100; e["rect"].x = random.randint(0, WIDTH-90)
                        e["type"] = random.randint(0, 2)

        # Gambar Player
        cp = img_player.copy()
        cp.fill(p_col, special_flags=pygame.BLEND_RGB_MULT)
        screen.blit(cp, p_rect)
        if g["shield"]: pygame.draw.circle(screen, (0, 255, 0), (int(g["pos"].x+60), int(g["pos"].y+60)), 85, 4)

        # UI
        screen.blit(font_s.render(f"SKOR: {g['skor']}", True, "white"), (30, 40))
        screen.blit(font_s.render(f"RANK: {g['rank']}", True, r_col), (30, 90))
        screen.blit(font_s.render(f"HP: {'❤️' * g['hp']}", True, "red"), (30, 140))
        if g["rank_timer"] > 0:
            m = font_b.render("RANK UP!", True, r_col)
            screen.blit(m, (WIDTH//2-m.get_width()//2, HEIGHT//2-100))
            g["rank_timer"] -= 1

    else:
        m = font_b.render("GAMEOVER", True, "red")
        screen.blit(m, (WIDTH//2-m.get_width()//2, HEIGHT//2-50))
        if pygame.mouse.get_pressed()[0]: g = reset_game()

    pygame.display.flip()