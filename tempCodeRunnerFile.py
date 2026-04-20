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