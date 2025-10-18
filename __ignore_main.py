from time import sleep
import os
from PIL import ImageGrab
import pygetwindow as gw
import re
import pytesseract
import pyautogui
import pandas as pd

try:
    import easyocr
    USE_EASYOCR = False
    print("Usando EasyOCR (sem necessidade do Tesseract)")
    # Inicializar o leitor de OCR para português e inglês
    reader = easyocr.Reader(['pt', 'en'])
except ImportError:
    USE_EASYOCR = False
    print("EasyOCR não encontrado. Tentando usar Tesseract...")


if not USE_EASYOCR:
    possible_paths = [
        r"C:\Users\danyllo\AppData\Local\Programs\Tesseract-OCR\tesseract.exe",
        r".\tesseract-portable\tesseract.exe",
        r".\tesseract-portable\Tesseract-OCR\tesseract.exe",
    ]

    tesseract_path = None
    for path in possible_paths:
        if os.path.exists(path):
            tesseract_path = path
            break

    if tesseract_path:
        pytesseract.pytesseract.tesseract_cmd = tesseract_path
        print(f"Tesseract encontrado em: {tesseract_path}")
    else:
        print("Tesseract não encontrado. Execute 'python setup_tesseract.py' para instalar.")

def captura_texto_da_janela(titulo_parcial):
    todas_janelas = [w for w in gw.getAllTitles() if w.strip()] 
    janelas = [w for w in todas_janelas if titulo_parcial.lower() in w.lower()]
    
    if not janelas:
        print(f"Janela '{titulo_parcial}' não encontrada.")
        print("Janelas disponíveis:")
        for i, janela in enumerate(todas_janelas[:10]): 
            print(f"  {i+1}. {janela}")
        if len(todas_janelas) > 10:
            print(f"  ... e mais {len(todas_janelas)-10} janelas")
        return ""
    
    janela = gw.getWindowsWithTitle(janelas[0])[0]
    if janela.isMinimized:
        print("Janela minimizada.")
        return ""

    bbox = (janela.left, janela.top, janela.right, janela.bottom)
    img = ImageGrab.grab(bbox)
    
    # Extrai o texto usando OCR
    if USE_EASYOCR:
        # Salva temporariamente a imagem para o EasyOCR
        temp_img_path = "temp_screenshot.png"
        img.save(temp_img_path)
        
        # Usa EasyOCR para extrair texto
        results = reader.readtext(temp_img_path)
        texto = "\n".join([result[1] for result in results])
        
        # Remove arquivo temporário
        if os.path.exists(temp_img_path):
            os.remove(temp_img_path)
    else:
        # Usa Tesseract
        if 'tesseract_path' in globals() and tesseract_path:
            texto = pytesseract.image_to_string(img, lang="eng")
        else:
            return "Erro: Nenhum OCR disponível"
    
    print(f"Texto extraído da janela '{titulo_parcial}':\n{texto}\n\n")
    
    return texto


def verifica_unidade(texto_extraido) -> str:
    item = "N/D"

    matches = re.findall(r'(PL|EE|PT|PK|CD)', texto_extraido)
    ultimo_unid = str(len(matches))

    if matches:
        ultimo_codigo = matches[-1]
        print(f"Código {item}: {ultimo_codigo}, Valor: {ultimo_unid}")
    else:
        print("Nenhuma correspondência encontrada.")

    return ultimo_unid

verifica_unidade2 = verifica_unidade(captura_texto_da_janela("Advantage Virtual Terminal")) 

class HighJumo():
    def __init__(self, usuario: str, senha: str, patrimonio: str):
        self.usuario = usuario
        self.senha = senha
        self.patrimonio = patrimonio
        print("Inicializando HighJumo com os dados do usuário.")
        pyautogui.sleep(2)

    def start(self) -> str:
        pyautogui.write(self.usuario, interval=0.3)
        pyautogui.press('enter')
        print("Usuário digitado e enviado.")

        pyautogui.write(self.senha, interval=0.3)
        pyautogui.press('enter')
        print("Senha digitada e enviada.")

        pyautogui.write(self.patrimonio, interval=0.3)
        pyautogui.press('enter')
        print("Patrimônio digitado e enviado.")

        print("Login concluído!")
        return 'login com sucesso!'

    def controle_ajuste(self) -> str:
        pyautogui.write("1", interval=0.3)
        pyautogui.press('enter')
        print("Controle passo 1 executado.")

        pyautogui.write("2", interval=0.3)
        pyautogui.press('enter')
        print("Controle passo 2 executado.")

        pyautogui.write("1", interval=0.3)
        pyautogui.press('enter')
        print("Controle passo 3 executado.")

        print("Controle de ajuste concluído!")
        return f'{self.usuario} Conectou em Ajuste Físico'

    def ajuste_fisico(self) -> str:
        file_path = 'Banco de dados.xlsx'
        print("Abrindo o arquivo de dados:", file_path)
        excel_file = pd.ExcelFile(file_path)
        print("Planilhas disponíveis:", excel_file.sheet_names)

        sheet_data = excel_file.parse('Ajuste Físico')
        qtde = excel_file.parse('Ajuste Físico')
        print("Dados da planilha 'Ajuste Físico' lidos com sucesso.")

        itens = sheet_data['Itens']
        quantidades = qtde['Qtde']

        for item, quantidade in zip(itens, quantidades):
            pyautogui.write(f'{item}', interval=0.3)
            pyautogui.press('enter')
            print(f"Item {item} enviado para processamento.")
            sleep(0.5)

            # Verifica se o item é múltiplo
            verificar = AnaliseImg(texto_alvo="MÚLTIPLO")
            mult = verificar.verifica_texto()
            if mult:
                print(f'Item {item} é MÚLTIPLO!')
                pyautogui.press('F8')
                sleep(1)
            else:
                print(f'Item {item} não é MÚLTIPLO.')

            sleep(1)

            verificar = AnaliseImg(texto_alvo="MÚLTIPLO")
            mult = verificar.verifica_texto()
            if mult:
                print(f'Item {item} é MÚLTIPLO!')
                pyautogui.press('F8')
                sleep(1)
            else:
                print(f'Item {item} não é MÚLTIPLO.')


            # Verificação de vencimento
            sleep(1)
            verificar = AnaliseImg(texto_alvo="VENCIMENTO")
            data = verificar.verifica_texto()

            if data:
                print(f'Item {item} possui DATA DE VENCIMENTO!')
                pyautogui.write('01102025', interval=0.3)  # Data para o Paleativo
                pyautogui.press('enter')
            else:
                sleep(1)
                verificar = AnaliseImg(texto_alvo="VENCIMENTO")
                data = verificar.verifica_texto()
                if data:
                    sleep(1)
                    verificar = AnaliseImg(texto_alvo="VENCIMENTO")
                    data = verificar.verifica_texto()
                    print(f'Item {item} não apresentou data de vencimento.')

            pyautogui.press('F8', interval=0.3)
            sleep(1)

            # Verificação de unidade
            verificar = AnaliseImg(texto_alvo="CD")
            unidade = verificar.verifica_unidade(item=item)
            print(f"Unidade para o item {item} extraída: {unidade}")
            sleep(1)

            verificar = AnaliseImg(texto_alvo="Comprimento")
            unid = verificar.verifica_texto()
            sleep(1)

            if data:
                print(f'Item {item} possui Comprimento!')
                pyautogui.write('4', interval=0.3)
                pyautogui.press('enter')
                verificar = AnaliseImg(texto_alvo="Comprimento")
                unid = verificar.verifica_texto()
                if unid:
                    sleep(1)
                    print(f'Item {item} possui Comprimento 2x!')
                    pyautogui.write('3', interval=0.3)
                    pyautogui.press('enter')
                    verificar = AnaliseImg(texto_alvo="Comprimento")
                    unid = verificar.verifica_texto()
                    sleep(1)
                    if unid:
                        print(f'Item {item} possui Comprimento 3x!')
                        pyautogui.write('2', interval=0.3)
                        pyautogui.press('enter')

            pyautogui.write(unidade, interval=0.3)
            pyautogui.press('enter')
            sleep(1)
            # Envio da quantidade do item
            pyautogui.write(f"{quantidade}", interval=0.3)
            pyautogui.press('enter')
            print(f"Quantidade {quantidade} para o item {item} enviada.")

            sleep(1)
            verificar = AnaliseImg(texto_alvo="MÚLTIPLA.")
            continuar = verificar.verifica_texto()
            print(f"Confirmação MÚLTIPLA para o item {item}: {continuar}")
            sleep(1)

            if continuar:
                print(f'Item {item} solicitou confirmação MÚLTIPLA.')
                pyautogui.write('S', interval=0.3)
                pyautogui.press('enter')

        pyautogui.press('F3')
        pyautogui.press('enter')
        print("Processo de ajuste físico concluído com sucesso!")
        return "Processo executado com sucesso!"

def execucao(user: str, pas: str, patrim: str, ender: str, limpar: bool, uz: str) -> str:

    usuario = HighJumo(usuario=user, senha=pas, patrimonio=patrim)
    status = usuario.start()
    print(status)

    status = usuario.controle_ajuste()
    print(status)

    pyautogui.write(ender, interval=0.3)
    pyautogui.press('enter')
    limp = "S" if limpar == True else "N"
    pyautogui.write(limp, interval=0.3)
    pyautogui.press('enter')
    pyautogui.write(uz, interval=0.3)
    pyautogui.press('enter')

    ajuste = usuario.ajuste_fisico()
    print(ajuste)

    return 'Concluido [True]'


#resultado = execucao(user='110814', pas='8827', patrim='99043', ender='D777-022-0', limpar=True, uz='555')