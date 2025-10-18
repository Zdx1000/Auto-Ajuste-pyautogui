import mss
import pytesseract
from PIL import Image, ImageFilter
import pyautogui
from time import sleep
import re
import sys
import os
from pathlib import Path

def selecionar_area():
    titulo = "Advantage Virtual Terminal"
    try:
        windows = pyautogui.getWindowsWithTitle(titulo)
    except AttributeError as err:
        raise RuntimeError("pyautogui não oferece getWindowsWithTitle nesta instalação.") from err

    if not windows:
        raise RuntimeError(f'Janela "{titulo}" não encontrada.')

    janela = next((w for w in windows if titulo.lower() in w.title.lower()), windows[0])

    if janela.isMinimized:
        janela.restore()
        sleep(0.5)

    janela.activate()
    sleep(0.5)

    monitor = {
        'top': janela.top+180,
        'left': janela.left+120,
        'width': janela.width-235,
        'height': janela.height-300
    }
    return monitor

monitor = None


def _get_monitor():
    """Lazily resolve the capture region once the target window is available."""
    global monitor
    if monitor is None:
        monitor = selecionar_area()
    return monitor


if __name__ == '__main__':
    selecionar_area()

class AnaliseImg:
    def __init__(self, texto_alvo):
        self.texto_alvo = texto_alvo
        tesseract_candidates = []

        meipass = getattr(sys, "_MEIPASS", None)
        if meipass:
            tesseract_candidates.append(Path(meipass) / "Tesseract-OCR" / "tesseract.exe")

        nuitka_temp = os.environ.get("NUITKA_ONEFILE_TEMP")
        if nuitka_temp:
            tesseract_candidates.append(Path(nuitka_temp) / "Tesseract-OCR" / "tesseract.exe")

        module_root = Path(__file__).resolve().parent.parent
        tesseract_candidates.append(module_root / "Tesseract-OCR" / "tesseract.exe")

        exe_dir = Path(sys.argv[0]).resolve().parent
        tesseract_candidates.append(exe_dir / "Tesseract-OCR" / "tesseract.exe")

        tesseract_candidates.append(Path("Tesseract-OCR") / "tesseract.exe")
        tesseract_candidates.append(Path(r"C:\Users\danyllo\AppData\Local\Programs\Tesseract-OCR\tesseract.exe"))

        for candidate in tesseract_candidates:
            if candidate.exists():
                pytesseract.pytesseract.tesseract_cmd = str(candidate)
                break
        else:
            pytesseract.pytesseract.tesseract_cmd = "tesseract"

    def verifica_texto(self) -> bool:
        try:
            mon = _get_monitor()
        except RuntimeError:
            return False
        with mss.mss() as sct:
            screenshot = sct.grab(mon)
            img = Image.frombytes("RGB", (mon['width'], mon['height']), screenshot.rgb)

        nova_largura = img.width * 2
        nova_altura = img.height * 2
        img = img.resize((nova_largura, nova_altura), Image.Resampling.BICUBIC)
        img = img.convert("L")
        img = img.filter(ImageFilter.MedianFilter(size=3))
        threshold_value = 110
        img = img.point(lambda p: 255 if p > threshold_value else 0)

        custom_config = r'--oem 3 --psm 6'

        texto_extraido = pytesseract.image_to_string(img, lang='por', config=custom_config)

        validacao = self.texto_alvo in texto_extraido
        return validacao

    def verifica_unidade(self, item) -> str:
        try:
            mon = _get_monitor()
        except RuntimeError:
            return "0"
        with mss.mss() as sct:
            screenshot = sct.grab(mon)
            img = Image.frombytes("RGB", (mon['width'], mon['height']), screenshot.rgb)


        nova_largura = img.width * 2
        nova_altura = img.height * 2
        img = img.resize((nova_largura, nova_altura), Image.Resampling.BICUBIC)
        img = img.convert("L")
        img = img.filter(ImageFilter.MedianFilter(size=3))
        threshold_value = 110
        img = img.point(lambda p: 255 if p > threshold_value else 0)

        custom_config = r'--oem 3 --psm 6'
        texto_extraido = pytesseract.image_to_string(img, lang='por', config=custom_config)

        matches = re.findall(r'(PL|EE|PT|PK|CD)', texto_extraido)
        ultimo_unid = str(len(matches))

        return ultimo_unid
    
    def verifica_mult(self, item) -> str:
        try:
            mon = _get_monitor()
        except RuntimeError:
            return ""
        with mss.mss() as sct:
            screenshot = sct.grab(mon)
            img = Image.frombytes("RGB", (mon['width'], mon['height']), screenshot.rgb)

        nova_largura = img.width * 2
        nova_altura = img.height * 2
        img = img.resize((nova_largura, nova_altura), Image.Resampling.BICUBIC)
        img = img.convert("L")
        img = img.filter(ImageFilter.MedianFilter(size=3))
        threshold_value = 110
        img = img.point(lambda p: 255 if p > threshold_value else 0)

        custom_config = r'--oem 3 --psm 6'
        texto_extraido = pytesseract.image_to_string(img, lang='por', config=custom_config)
        linhas = [linha.strip() for linha in texto_extraido.splitlines() if linha.strip()]

        item_str = str(item).strip()

        for linha in linhas:
            if item_str in linha:
                match_inicio = re.match(r"\s*(\d+)", linha)
                if match_inicio:
                    valor = match_inicio.group(1)
                    return valor

                match_meio = re.search(rf"(\d+)\s+{re.escape(item_str)}", linha)
                if match_meio:
                    valor = match_meio.group(1)
                    return valor

        return ""
