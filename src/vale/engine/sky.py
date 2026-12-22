"""Tabelas do dia e do clima, sem pygame, para o servidor usar as mesmas do jogo."""

DAY_SECONDS = 1440
SKIES = {'Limpo': (0, 0, 0), 'Chuva': (.58, 0, .07), 'Tempestade': (1, 1, .14), 'Neblina': (0, 0, 1)}
NEXT = {'Limpo': ('Chuva', 'Chuva', 'Neblina'), 'Chuva': ('Tempestade', 'Tempestade', 'Neblina', 'Limpo'),
        'Tempestade': ('Chuva', 'Neblina'), 'Neblina': ('Limpo', 'Chuva')}
