.PHONY: run streamlit test clean

# ncurses terminal version (requires curses)
run:
	python3 main.py

# Streamlit web version (recommended)
streamlit:
	streamlit run app.py

test:
	python3 -m unittest test_tetris.py -v

clean:
	rm -rf __pycache__ .pytest_cache
	find . -name '*.pyc' -delete
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
