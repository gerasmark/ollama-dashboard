up:
	docker compose up --build -d

up-gpu:
	docker compose --profile gpu up --build -d

up-host-ollama:
	docker compose -f compose.host-ollama.yaml up --build -d

up-host-ollama-gpu:
	docker compose -f compose.host-ollama.yaml --profile gpu up --build -d

down:
	docker compose down

down-host-ollama:
	docker compose -f compose.host-ollama.yaml down

logs:
	docker compose logs -f ollama-monitor prometheus grafana

logs-host-ollama:
	docker compose -f compose.host-ollama.yaml logs -f ollama-monitor prometheus grafana

ps:
	docker compose ps

ps-host-ollama:
	docker compose -f compose.host-ollama.yaml ps

docs-serve:
	python3 -m mkdocs serve

docs-build:
	python3 -m mkdocs build
