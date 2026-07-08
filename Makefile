.PHONY: run test clean

run:
	python3 main.py

test:
	python3 -m pytest test_tetris.py -v

clean:
	rm -rf __pycache__ .pytest_cache
	find . -name '*.pyc' -delete
