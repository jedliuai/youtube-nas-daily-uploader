from .runner import run_upload


if __name__ == "__main__":
    result = run_upload("manual")
    print(result["message"])
