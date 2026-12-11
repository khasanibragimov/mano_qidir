ENV_FILE := $(wildcard .envs/.env)
COMPOSE := docker compose -f docker/docker-compose.yml $(if $(ENV_FILE),--env-file $(ENV_FILE))

.PHONY: up down logs test eval

up:      ## Yig'ish va ishga tushirish → http://localhost:8000
	$(COMPOSE) up --build -d

down:    ## To'xtatish (ma'lumotlar saqlanadi)
	$(COMPOSE) down

logs:    ## Jurnallarni kuzatish
	$(COMPOSE) logs -f

test:    ## Testlar
	python -m pytest -q

eval:    ## Qidiruv sifatini o'lchash
	python scripts/evaluate.py --details
