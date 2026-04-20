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
    return tuple(
        bool(not bit if random.random() < mutation_rate else bit)
        for bit in policy
    )

def crossover_policy(p1, p2):
    return tuple(bool(random.choice([a, b])) for a, b in zip(p1, p2))

# ================================
#   EVOLUTIONARY ALGORITHM (EA)
# ================================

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

def evolve_policies_EA(team, num_policies=12, generations=10, games_per_policy=4, old_policy=None):
    population = [random_policy() for _ in range(num_policies)]
    if old_policy:
        population[0] = to_pybool_tuple(old_policy)
    
    best_policy = None
    best_fitness = -1
    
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
            fitness = wins / games_per_policy
            fitnesses.append(fitness)
            
            # Store the best policy
            if fitness > best_fitness:
                best_fitness = fitness
                best_policy = pol
        
        top_idxs = np.argsort(fitnesses)[::-1][:num_policies // 2]
        next_gen = [to_pybool_tuple(population[i]) for i in top_idxs]
        
        while len(next_gen) < num_policies:
            p1, p2 = random.sample(next_gen, 2)
            child = crossover_policy(p1, p2)
            child = mutate_policy(child)
            child = to_pybool_tuple(child)
            next_gen.append(child)
        
        population = next_gen
        print(f"Generation {gen+1}: Best win rate {best_fitness:.2f}")
    
    print(f"Best policy found: {best_policy}, with win rate: {best_fitness:.2f}")
    return best_policy

# ====================== 
#   MAIN FUNCTION 
# ======================

def main():
    old_ea_policy = load_policy_txt(EA_POLICY_PATH)
    
    print("Evolving policy for Team EA with EA...")
    ea_policy = evolve_policies_EA('EA', num_policies=12, generations=7, games_per_policy=4, old_policy=old_ea_policy)
    
    # Save the best EA policy
    save_policy_txt(to_pybool_tuple(ea_policy), EA_POLICY_PATH)

    print("Game Over, using the best policy found.")
    
if __name__ == "__main__":
    main()
