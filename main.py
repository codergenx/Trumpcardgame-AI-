import pygame
from TRUMPGAMEAI import Game, WINDOW_WIDTH, WINDOW_HEIGHT, FPS
from ai_agents import PSOAgent, EAAgent, AlphaBetaAgent

def main():
    game = Game()
    pso_agent = PSOAgent()
    ea_agent = EAAgent()
    alpha_beta_agent = AlphaBetaAgent()
    
    game.deal_cards()
    running = True
    
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            
            if event.type == pygame.MOUSEBUTTONDOWN:
                # Handle human player moves
                if game.current_player == 0:
                    mouse_pos = pygame.mouse.get_pos()
                    for card in game.players[0].cards:
                        if card.rect.collidepoint(mouse_pos):
                            game.play_card(0, card)
                            break
        
        # Handle AI moves
        if game.current_player == 1:  # PSO Agent
            card = pso_agent.evaluate_move(game.players[1].cards, game.played_cards, game.trump_suit)
            game.play_card(1, card)
        elif game.current_player == 2:  # EA Agent
            card = ea_agent.evaluate_move(game.players[2].cards, game.played_cards, game.trump_suit)
            game.play_card(2, card)
        elif game.current_player == 3:  # Alpha-Beta Agent
            card = alpha_beta_agent.evaluate_move(game.players[3].cards, game.played_cards, game.trump_suit)
            game.play_card(3, card)
        
        game.draw()
        pygame.time.Clock().tick(FPS)
        
        # Check for game end
        if game.team_scores[1] >= 7 or game.team_scores[2] >= 7:
            running = False
    
    pygame.quit()

if __name__ == "__main__":
    main()