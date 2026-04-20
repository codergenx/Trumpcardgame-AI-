import pygame
import random
import numpy as np
import sys

# =============================
#   CARD GAME LOGIC & UTILITIES
# =============================

SUITS = ['hearts', 'diamonds', 'clubs', 'spades']
RANKS = ['2', '3', '4', '5', '6', '7', '8', '9', '10', 'J', 'Q', 'K', 'A']
RANK_VALUES = {r: i for i, r in enumerate(RANKS, start=2)}

class Card:
    def __init__(self, suit, rank):
        self.suit = suit
        self.rank = rank
        self.value = RANK_VALUES[rank]
    def __str__(self):
        return f"{self.rank} of {self.suit.title()}"
    def __repr__(self):
        return str(self)
    def equals(self, other):
        return self.suit == other.suit and self.rank == other.rank

def create_deck():
    return [Card(suit, rank) for suit in SUITS for rank in RANKS]

def deal(deck):
    random.shuffle(deck)
    return [deck[i::4] for i in range(4)]

def choose_trump(hand):
    suit_counts = {s: 0 for s in SUITS}
    for card in hand:
        suit_counts[card.suit] += 1
    trump = max(suit_counts, key=suit_counts.get)
    return trump

def valid_plays(hand, lead_suit, trump_suit):
    follow_suit_cards = [card for card in hand if card.suit == lead_suit]
    if lead_suit and follow_suit_cards:
        return follow_suit_cards
    return hand

def determine_winner(cards_played, lead_suit, trump_suit):
    trump_cards = [(p, c) for p, c in cards_played if c.suit == trump_suit]
    if trump_cards:
        winner = max(trump_cards, key=lambda x: x[1].value)
    else:
        lead_suit_cards = [(p, c) for p, c in cards_played if c.suit == lead_suit]
        winner = max(lead_suit_cards, key=lambda x: x[1].value)
    return winner[0]

def remove_card_from_hand(hand, card_to_remove):
    for i, card in enumerate(hand):
        if card.equals(card_to_remove):
            return hand.pop(i)
    raise ValueError("Card to remove not found in hand.")

# ============================
#   POLICY & PERSISTENCE UTILS
# ============================

EA_POLICY_PATH = "ea_policy.txt"
PSO_POLICY_PATH = "pso_policy.txt"

def to_pybool_tuple(tup):
    # Convert any tuple of truthy values to Python bools
    return tuple(bool(x) for x in tup)

def save_policy_txt(policy, path):
    policy = to_pybool_tuple(policy)
    with open(path, "w") as f:
        f.write(",".join(str(int(b)) for b in policy))

def load_policy_txt(path):
    try:
        with open(path, "r") as f:
            line = f.read().strip()
            return tuple(bool(int(x)) for x in line.split(","))
    except (FileNotFoundError, ValueError):
        return None

def random_policy():
    return (random.choice([True, False]), random.choice([True, False]), random.choice([True, False]))

def policy_from_vector(vec):
    # Always outputs tuple of Python bools
    return tuple(bool(v > 0.5) for v in vec)

def policy_to_vector(policy):
    return np.array([1.0 if b else 0.0 for b in policy])

def mutate_policy(policy, mutation_rate=0.2):
    # Ensures output is Python bool tuple
    policy_list = list(policy)
    n = len(policy_list)
    
    # We mutate only if a random number is less than mutation_rate
    if random.random() < mutation_rate:
        # Pick two random indices to swap
        idx1, idx2 = random.sample(range(n), 2)
        
        # Swap the two values in the policy
        policy_list[idx1], policy_list[idx2] = policy_list[idx2], policy_list[idx1]
    
    return tuple(policy_list)


def crossover_policy(p1, p2):
    # Ensures output is Python bool tuple
    return tuple(bool(random.choice([a, b])) for a, b in zip(p1, p2))

def policy_play_card(hand, lead_suit, trump_suit, cards_played, policy):
    play_highest_if_lead, save_trump, play_lowest = policy
    playable = valid_plays(hand, lead_suit, trump_suit)
    trumps = [c for c in playable if c.suit == trump_suit]
    lead_cards = [c for c in playable if c.suit == lead_suit]
    if not lead_suit:
        if play_highest_if_lead:
            return max(playable, key=lambda c: c.value)
        else:
            return min(playable, key=lambda c: c.value)
    if save_trump and lead_cards:
        return min(lead_cards, key=lambda c: c.value)
    if play_lowest:
        return min(playable, key=lambda c: c.value)
    return random.choice(playable)

# =========================================
#   UI FUNCTIONS (PYGAME RELATED FUNCTIONS)
# =========================================

def load_card_images():
    card_imgs = {}
    for suit in SUITS:
        for rank in RANKS:
            fname = f"cards/{rank}_{suit}.png"
            try:
                img = pygame.image.load(fname)
                img = pygame.transform.scale(img, (60, 90))
                card_imgs[(suit, rank)] = img
            except Exception:
                card_imgs[(suit, rank)] = None
    return card_imgs

def draw_card_img(surface, card, pos, card_imgs, selected=False):
    x, y = pos
    img = card_imgs.get((card.suit, card.rank))
    card_width, card_height = 60, 90
    if img:
        surface.blit(img, (x, y))
        if selected:
            pygame.draw.rect(surface, (255, 220, 40), pygame.Rect(x, y, card_width, card_height), 4, border_radius=7)
    else:
        rect = pygame.Rect(x, y, card_width, card_height)
        color = (255, 255, 255) if not selected else (255, 230, 128)
        pygame.draw.rect(surface, color, rect, border_radius=7)
        pygame.draw.rect(surface, (0, 0, 0), rect, 2, border_radius=7)
        font = pygame.font.SysFont(None, 32)
        rank_text = font.render(f"{card.rank}", True, (0, 0, 0))
        surface.blit(rank_text, (x + 6, y + 6))
        suit_color = {
            'hearts': (200, 0, 0),
            'diamonds': (200, 0, 0),
            'clubs': (0, 100, 0),
            'spades': (0, 0, 0)
        }[card.suit]
        suit_letter = card.suit[0].upper()
        suit_text = font.render(suit_letter, True, suit_color)
        surface.blit(suit_text, (x + 6, y + card_height - 30))

def choose_team_screen(screen, font):
    screen.fill((34, 138, 34))
    title = font.render("Choose Your Team", True, (255, 255, 255))
    team_ea = font.render("1 - Team EA", True, (255, 255, 255))
    team_pso = font.render("2 - Team PSO", True, (255, 255, 255))

    ea_rect = pygame.Rect(250, 200, 200, 50)
    pso_rect = pygame.Rect(250, 300, 200, 50)

    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                mx, my = pygame.mouse.get_pos()
                if ea_rect.collidepoint(mx, my):
                    return 'EA', 0
                elif pso_rect.collidepoint(mx, my):
                    return 'PSO', 1

        screen.fill((34, 138, 34))
        screen.blit(title, (240, 100))
        pygame.draw.rect(screen, (70, 130, 180), ea_rect)
        pygame.draw.rect(screen, (180, 130, 70), pso_rect)
        screen.blit(team_ea, (ea_rect.x + 50, ea_rect.y + 10))
        screen.blit(team_pso, (pso_rect.x + 40, pso_rect.y + 10))
        pygame.display.flip()

def show_hand(screen, hand, selected_idx, card_imgs):
    n = len(hand)
    card_width = 60
    card_height = 90
    cards_per_row = (n + 1) // 2
    spacing_x = min(60, max(10, (700 - 2*20 - card_width) // max(1, cards_per_row-1))) if cards_per_row > 1 else 0
    start_x = max(20, (700 - ((cards_per_row-1) * spacing_x + card_width)) // 2)
    row_y = [370, 470]
    for i, card in enumerate(hand):
        row = 0 if i < cards_per_row else 1
        idx_in_row = i if row == 0 else i - cards_per_row
        pos = (start_x + idx_in_row * spacing_x, row_y[row])
        draw_card_img(screen, card, pos, card_imgs, selected=(i == selected_idx))

def show_played_cards(screen, cards_played, human_player, card_imgs):
    positions = [
        (300, 420),
        (580, 270),
        (300, 200),
        (120, 270)
    ]
    font = pygame.font.SysFont(None, 26)
    for slot, (x, y) in enumerate(positions):
        player_at_slot = (human_player + slot) % 4
        for (player, card) in cards_played:
            if player == player_at_slot:
                draw_card_img(screen, card, (x, y), card_imgs, selected=False)
                label = "You" if slot == 0 else f"P{player_at_slot+1}"
                color = (10, 80, 200) if slot == 0 else (50, 50, 50)
                screen.blit(font.render(label, True, color), (x, y-18))

def draw_scores(screen, tricks_won):
    font = pygame.font.SysFont(None, 32)
    text_ea = font.render(f"Team EA Score: {tricks_won['EA']}", True, (255, 255, 255))
    text_pso = font.render(f"Team PSO Score: {tricks_won['PSO']}", True, (255, 255, 255))
    screen.blit(text_ea, (20, 10))
    screen.blit(text_pso, (500, 10))

def pygame_play_card(hand, cards_played, lead_suit, trump_suit, human_player, card_imgs, tricks_won):
    screen = pygame.display.get_surface()
    selected_idx = 0
    playable = valid_plays(hand, lead_suit, trump_suit)
    running = True
    chosen_card = None
    info_font = pygame.font.SysFont(None, 20)
    heading_font = pygame.font.SysFont(None, 20)

    while running:
        screen.fill((34, 138, 34))
        heading_text = heading_font.render("Trump Card Game", True, (255, 255, 255))
        trump_text = heading_font.render(f"Trump Suit: {trump_suit.title()}", True, (255, 255, 255))
        screen.blit(heading_text, (220, 20))
        screen.blit(trump_text, (240, 50))
        draw_scores(screen, tricks_won)
        screen.blit(info_font.render('Your Hand:', True, (255,255,255)), (40, 330))
        screen.blit(info_font.render('Cards Played So Far:', True, (255,255,255)), (240, 90))
        show_hand(screen, hand, selected_idx, card_imgs)
        show_played_cards(screen, cards_played, human_player, card_imgs)
        pygame.display.flip()
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_LEFT:
                    selected_idx = (selected_idx - 1) % len(hand)
                elif event.key == pygame.K_RIGHT:
                    selected_idx = (selected_idx + 1) % len(hand)
                elif event.key == pygame.K_RETURN or event.key == pygame.K_SPACE:
                    if hand[selected_idx] in playable:
                        chosen_card = hand[selected_idx]
                        running = False
                        break
    return chosen_card

# ==========================
#   GAME SIMULATION HELPERS
# ==========================

def ai_play_card_policy(hand, cards_played, lead_suit, trump_suit, player, policies):
    policy = policies[player]
    return policy_play_card(hand, lead_suit, trump_suit, cards_played, policy)

def play_full_game_with_policies(policies):
    deck = create_deck()
    hands = deal(deck)
    trump_suit = choose_trump(hands[0])
    teams = {0: 'EA', 1: 'PSO', 2: 'EA', 3: 'PSO'}
    tricks_won = {'EA': 0, 'PSO': 0}
    player_order = [0, 1, 2, 3]
    leader = 0

    while tricks_won['EA'] < 7 and tricks_won['PSO'] < 7 and all(len(h) > 0 for h in hands):
        cards_played = []
        lead_suit = None
        for i in range(4):
            player = player_order[(player_order.index(leader) + i) % 4]
            hand = hands[player]
            pol = policies[player]
            card = policy_play_card(hand, lead_suit, trump_suit, cards_played, pol)
            if i == 0:
                lead_suit = card.suit
            hand.remove(card)
            cards_played.append((player, card))
        winner = determine_winner(cards_played, lead_suit, trump_suit)
        tricks_won[teams[winner]] += 1
        leader = winner
    winner_team = max(tricks_won, key=tricks_won.get)
    return winner_team

def evaluate_policy(policy, team, n_games=40):
    # policy must be tuple of bools!
    policy = to_pybool_tuple(policy)
    wins = 0
    for _ in range(n_games):
        policies = [random_policy() for _ in range(4)]
        if team == 'EA':
            policies[0] = policies[2] = policy
        else:
            policies[1] = policies[3] = policy
        winner = play_full_game_with_policies(policies)
        if winner == team:
            wins += 1
    return wins / n_games

# =============================
#   EVOLUTIONARY ALGORITHM (EA)
# =============================

def evolve_policies_EA(team, num_policies=12, generations=10, games_per_policy=4, old_policy=None):
    population = [random_policy() for _ in range(num_policies)]
    if old_policy:
        population[0] = to_pybool_tuple(old_policy)
    for gen in range(generations):
        fitnesses = []
        for pol in population:
            pol = to_pybool_tuple(pol)
            wins = 0
            for _ in range(games_per_policy):
                policies = [random_policy() for _ in range(4)]
                if team == 'EA':
                    policies[0] = policies[2] = pol
                else:
                    policies[1] = policies[3] = pol
                win = play_full_game_with_policies(policies)
                if win == team:
                    wins += 1
            fitnesses.append(wins / games_per_policy)
        top_idxs = np.argsort(fitnesses)[::-1][:num_policies // 2]
        next_gen = [to_pybool_tuple(population[i]) for i in top_idxs]
        while len(next_gen) < num_policies:
            p1, p2 = random.sample(next_gen, 2)
            child = crossover_policy(p1, p2)
            child = mutate_policy(child)
            child = to_pybool_tuple(child)
            next_gen.append(child)
        population = next_gen
        print(f"Team {team} EA Gen {gen+1}: Best win rate {max(fitnesses):.2f}")
    best_policy = to_pybool_tuple(population[np.argmax(fitnesses)])
    print(f"Best {team} EA policy: {best_policy}, as int: {[int(b) for b in best_policy]}")
    return best_policy

def compare_ea_configs():
    mutation_rates = [0.1, 0.2, 0.3, 0.5]
    results = []
    for rate in mutation_rates:
        print(f"\nEA: Testing mutation_rate={rate}")
        def mutate_policy_custom(policy):
            return tuple(
                bool(not bit if random.random() < rate else bit)
                for bit in policy
            )
        population = [random_policy() for _ in range(12)]
        for gen in range(7):
            fitnesses = []
            for pol in population:
                pol = to_pybool_tuple(pol)
                wins = 0
                for _ in range(4):
                    policies = [random_policy() for _ in range(4)]
                    policies[0] = policies[2] = pol
                    win = play_full_game_with_policies(policies)
                    if win == 'EA':
                        wins += 1
                fitnesses.append(wins / 4)
            top_idxs = np.argsort(fitnesses)[::-1][:6]
            next_gen = [to_pybool_tuple(population[i]) for i in top_idxs]
            while len(next_gen) < 12:
                p1, p2 = random.sample(next_gen, 2)
                child = crossover_policy(p1, p2)
                child = mutate_policy_custom(child)
                child = to_pybool_tuple(child)
                next_gen.append(child)
            population = next_gen
        best = to_pybool_tuple(population[np.argmax(fitnesses)])
        win_rate = evaluate_policy(best, 'EA')
        print(f"Mutation rate {rate:.2f} | Policy {best} | as int {[int(b) for b in best]} | Test win rate: {win_rate:.2f}")
        results.append((rate, best, win_rate))
    print("\nEA Comparison Results:")
    for rate, pol, win in results:
        print(f"Mutation {rate:.2f} -> Policy {pol}, Win rate: {win:.2f}")

# ======================
#   PARTICLE SWARM OPTIM
# ======================

def evolve_policies_PSO(team, num_particles=12, generations=10, games_per_policy=4, old_policy=None):
    dim = 3
    swarm = np.random.rand(num_particles, dim)
    if old_policy:
        swarm[0] = np.array([1.0 if b else 0.0 for b in to_pybool_tuple(old_policy)])
    velocities = np.random.rand(num_particles, dim) * 0.1
    pbest = np.copy(swarm)
    pbest_scores = np.zeros(num_particles)
    def fitness(vec):
        pol = policy_from_vector(vec)
        pol = to_pybool_tuple(pol)
        wins = 0
        for _ in range(games_per_policy):
            policies = [random_policy() for _ in range(4)]
            if team == 'PSO':
                policies[1] = policies[3] = pol
            else:
                policies[0] = policies[2] = pol
            win = play_full_game_with_policies(policies)
            if win == team:
                wins += 1
        return wins / games_per_policy
    for i in range(num_particles):
        pbest_scores[i] = fitness(pbest[i])
    gbest_idx = np.argmax(pbest_scores)
    gbest = np.copy(pbest[gbest_idx])
    gbest_score = pbest_scores[gbest_idx]
    w, c1, c2 = 0.5, 1.2, 1.2
    for gen in range(generations):
        for i in range(num_particles):
            r1, r2 = np.random.rand(dim), np.random.rand(dim)
            velocities[i] = (w * velocities[i] + c1 * r1 * (pbest[i] - swarm[i]) + c2 * r2 * (gbest - swarm[i]))
            swarm[i] = np.clip(swarm[i] + velocities[i], 0, 1)
            score = fitness(swarm[i])
            if score > pbest_scores[i]:
                pbest[i] = np.copy(swarm[i])
                pbest_scores[i] = score
                if score > gbest_score:
                    gbest = np.copy(swarm[i])
                    gbest_score = score
        print(f"Team {team} PSO Gen {gen+1}: Best win rate {gbest_score:.2f}")
    best_policy = to_pybool_tuple(policy_from_vector(gbest))
    print(f"Best {team} PSO policy: {best_policy}, as int: {[int(b) for b in best_policy]}")
    return best_policy

def compare_pso_configs():
    inertia = [0.3, 0.5, 0.8]
    cognitive = [0.8, 1.2, 2.0]
    social = [0.8, 1.2, 2.0]
    results = []
    for w in inertia:
        for c1 in cognitive:
            for c2 in social:
                print(f"\nPSO: Testing w={w}, c1={c1}, c2={c2}")
                dim = 3
                swarm = np.random.rand(12, dim)
                velocities = np.random.rand(12, dim) * 0.1
                pbest = np.copy(swarm)
                pbest_scores = np.zeros(12)
                def fitness(vec):
                    pol = policy_from_vector(vec)
                    pol = to_pybool_tuple(pol)
                    wins = 0
                    for _ in range(4):
                        policies = [random_policy() for _ in range(4)]
                        policies[1] = policies[3] = pol
                        win = play_full_game_with_policies(policies)
                        if win == 'PSO':
                            wins += 1
                    return wins / 4
                for i in range(12):
                    pbest_scores[i] = fitness(pbest[i])
                gbest_idx = np.argmax(pbest_scores)
                gbest = np.copy(pbest[gbest_idx])
                gbest_score = pbest_scores[gbest_idx]
                for gen in range(7):
                    for i in range(12):
                        r1, r2 = np.random.rand(dim), np.random.rand(dim)
                        velocities[i] = (
                            w * velocities[i]
                            + c1 * r1 * (pbest[i] - swarm[i])
                            + c2 * r2 * (gbest - swarm[i])
                        )
                        swarm[i] = np.clip(swarm[i] + velocities[i], 0, 1)
                        score = fitness(swarm[i])
                        if score > pbest_scores[i]:
                            pbest[i] = np.copy(swarm[i])
                            pbest_scores[i] = score
                            if score > gbest_score:
                                gbest = np.copy(swarm[i])
                                gbest_score = score
                best = to_pybool_tuple(policy_from_vector(gbest))
                win_rate = evaluate_policy(best, 'PSO')
                print(f"Params w={w:.2f}, c1={c1:.2f}, c2={c2:.2f} | Policy {best} | as int {[int(b) for b in best]} | Test win rate: {win_rate:.2f}")
                results.append(((w, c1, c2), best, win_rate))
    print("\nPSO Comparison Results:")
    for (w, c1, c2), pol, win in results:
        print(f"w={w:.2f}, c1={c1:.2f}, c2={c2:.2f} -> Policy {pol}, Win rate: {win:.2f}")

# ======================================
#   STRATEGY HEAD-TO-HEAD COMPARISON
# ======================================

def compare_final_strategies(ea_policy, pso_policy, n_games=100):
    teams = {0: 'EA', 1: 'PSO', 2: 'EA', 3: 'PSO'}
    policies = {0: to_pybool_tuple(ea_policy), 1: to_pybool_tuple(pso_policy),
                2: to_pybool_tuple(ea_policy), 3: to_pybool_tuple(pso_policy)}
    ea_wins = 0
    pso_wins = 0

    for _ in range(n_games):
        deck = create_deck()
        hands = deal(deck)
        trump_suit = choose_trump(hands[0])
        tricks_won = {'EA': 0, 'PSO': 0}
        player_order = [0, 1, 2, 3]
        leader = 0

        while tricks_won['EA'] < 7 and tricks_won['PSO'] < 7 and all(len(h) > 0 for h in hands):
            cards_played = []
            lead_suit = None
            for i in range(4):
                player = player_order[(player_order.index(leader) + i) % 4]
                hand = hands[player]
                policy = policies[player]
                card = policy_play_card(hand, lead_suit, trump_suit, cards_played, policy)
                if i == 0:
                    lead_suit = card.suit
                hand.remove(card)
                cards_played.append((player, card))
            winner = determine_winner(cards_played, lead_suit, trump_suit)
            tricks_won[teams[winner]] += 1
            leader = winner

        winner_team = max(tricks_won, key=tricks_won.get)
        if winner_team == 'EA':
            ea_wins += 1
        else:
            pso_wins += 1

    print("\n===== FINAL STRATEGY COMPARISON =====")
    print(f"EA Wins: {ea_wins}/{n_games} ({ea_wins/n_games:.2%})")
    print(f"PSO Wins: {pso_wins}/{n_games} ({pso_wins/n_games:.2%})")
    if ea_wins > pso_wins:
        print(">> Evolutionary Algorithm (EA) strategy is better overall!")
    elif pso_wins > ea_wins:
        print(">> Particle Swarm Optimization (PSO) strategy is better overall!")
    else:
        print(">> Both strategies perform equally well (tie)!")

# ================
#   MAIN FUNCTION
# ================

def main():
    old_ea_policy = load_policy_txt(EA_POLICY_PATH)
    old_pso_policy = load_policy_txt(PSO_POLICY_PATH)

    print("Evolving policy for Team EA with EA...")
    ea_policy = evolve_policies_EA('EA', num_policies=12, generations=7, games_per_policy=4, old_policy=old_ea_policy)
    print("Evolving policy for Team PSO with PSO...")
    pso_policy = evolve_policies_PSO('PSO', num_particles=12, generations=7, games_per_policy=4, old_policy=old_pso_policy)

    # Always save as pybool tuples
    save_policy_txt(to_pybool_tuple(ea_policy), EA_POLICY_PATH)
    save_policy_txt(to_pybool_tuple(pso_policy), PSO_POLICY_PATH)

    pygame.init()
    screen = pygame.display.set_mode((700, 550))
    pygame.display.set_caption("Trump Card Game")
    font = pygame.font.SysFont(None, 20)
    human_team, human_player = choose_team_screen(screen, font)
    teams = {0: 'EA', 1: 'PSO', 2: 'EA', 3: 'PSO'}
    policies = {0: to_pybool_tuple(ea_policy), 1: to_pybool_tuple(pso_policy), 2: to_pybool_tuple(ea_policy), 3: to_pybool_tuple(pso_policy)}
    deck = create_deck()
    hands = deal(deck)
    trump_suit = choose_trump(hands[0])
    tricks_won = {'EA': 0, 'PSO': 0}
    player_order = [0, 1, 2, 3]
    leader = 0
    card_imgs = load_card_images()

    running_game = True
    while running_game and tricks_won['EA'] < 7 and tricks_won['PSO'] < 7 and all(len(h) > 0 for h in hands):
        print(f"\nTricks Won: {tricks_won}")
        print(f"Player {leader+1} leads")
        cards_played = []
        lead_suit = None
        heading_text = font.render("Trump Card Game", True, (255, 255, 255))
        trump_text = font.render(f"Trump Suit: {trump_suit.title()}", True, (255, 255, 255))

        for i in range(4):
            player = player_order[(player_order.index(leader) + i) % 4]
            hand = hands[player]
            if player == human_player:
                if i == 0:
                    card = pygame_play_card(hand, cards_played, None, trump_suit, human_player, card_imgs, tricks_won)
                    lead_suit = card.suit
                else:
                    card = pygame_play_card(hand, cards_played, lead_suit, trump_suit, human_player, card_imgs, tricks_won)
            else:
                if i == 0:
                    card = ai_play_card_policy(hand, cards_played, None, trump_suit, player, policies)
                    lead_suit = card.suit
                else:
                    card = ai_play_card_policy(hand, cards_played, lead_suit, trump_suit, player, policies)
            hand.remove(card)
            cards_played.append((player, card))
            print(f"Player {player+1} plays {card}")

            screen.fill((34, 138, 34))
            screen.blit(heading_text, (220, 20))
            screen.blit(trump_text, (240, 50))
            font_small = pygame.font.SysFont(None, 20)
            screen.blit(font_small.render('Cards Played So Far:', True, (255, 255, 255)), (240, 90))
            show_played_cards(screen, cards_played, human_player, card_imgs)
            draw_scores(screen, tricks_won)
            pygame.display.flip()
            pygame.time.wait(500)

        winner = determine_winner(cards_played, lead_suit, trump_suit)
        print(f"Player {winner+1} wins the trick")
        tricks_won[teams[winner]] += 1
        leader = winner

    print("Comparing EA configurations...")
    compare_ea_configs()
    print("Comparing PSO configurations...")
    compare_pso_configs()

    print("\nGame Over")
    print(f"Final Score: {tricks_won}")
    winner_team = max(tricks_won, key=tricks_won.get)
    print(f"Team {winner_team} wins!")
    pygame.quit()

    print("\nComparing best EA and PSO strategies head-to-head...")
    compare_final_strategies(ea_policy, pso_policy, n_games=100)

if __name__ == "__main__":
    main()
