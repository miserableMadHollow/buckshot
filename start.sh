#!/bin/bash
# Разработка с автоперезагрузкой
export FLASK_ENV=development
gunicorn --reload -w 2 --threads 2 --bind 0.0.0.0:5000 run:app