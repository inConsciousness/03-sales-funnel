#!/bin/bash
pip install -r requirements.txt -t build/
cp *.py build/
cd build && zip -r ../lambda.zip .
