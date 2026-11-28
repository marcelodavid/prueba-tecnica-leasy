.PHONY: up seed down test

up:	## Build and start backend (:8000) and client (:8080), waiting until healthy
	docker compose up --build -d --wait

seed:	## Load the assessment demo users and reservations
	docker compose exec backend python manage.py seed_assessment_data

down:	## Stop the stack (the SQLite volume is kept)
	docker compose down

test:	## Run backend tests locally
	PYTHONPATH=src uv run pytest
