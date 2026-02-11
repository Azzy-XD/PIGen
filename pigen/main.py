from multiprocessing import set_start_method, freeze_support
from gui import PiGenApp


if __name__ == "__main__":
    try:
        set_start_method("spawn")
    except RuntimeError:
        pass
    freeze_support()
    app = PiGenApp()
    app.run()
