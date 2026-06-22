.PHONY: data-ingest data-dbt ml-train ml-evaluate ml-predict api-dev api-test dashboard-dev dashboard-build infra-init infra-plan infra-apply

# Data
data-ingest:
	cd data/ingestion && pip install -r requirements.txt && python generate_synthetic.py --backfill

data-dbt:
	cd data/dbt && dbt deps && dbt run

# ML
ml-train:
	bq query --use_legacy_sql=false --parameter='train_cutoff_date:DATE:2026-05-01' "$$(cat ml/train.sql)"

ml-evaluate:
	bq query --use_legacy_sql=false --parameter='eval_start_date:DATE:2026-05-01' "$$(cat ml/evaluate.sql)"

ml-predict:
	bq query --use_legacy_sql=false "$$(cat ml/predict.sql)"

# API
api-dev:
	cd api && pip install -r requirements.txt && uvicorn main:app --reload

api-test:
	cd api && pytest -v

# Dashboard
dashboard-dev:
	cd dashboard && npm install && npm run dev

dashboard-build:
	cd dashboard && npm install && npm run build

dashboard-test:
	cd dashboard && npm test

# Infrastructure
infra-init:
	cd infra && terraform init

infra-plan:
	cd infra && terraform plan

infra-apply:
	cd infra && terraform apply
