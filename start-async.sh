#!/bin/bash
# gevent 
pip install gevent 
gunicorn -k gevent -w 4 --worker-connections 1000 --bind 0.0.0.0:5000 run:app