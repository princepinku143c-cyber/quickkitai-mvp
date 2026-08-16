import playwright
print("playwright OK", playwright.__version__ if hasattr(playwright, "__version__") else "")