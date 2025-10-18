
import pyautogui
from time import sleep

from init.BKP import AnaliseImg

class AutomacaoGUI:
    def __init__(self, aplicativo: str = "Advantage Virtual Terminal"):
        self.aplicativo = aplicativo

    def login_Withjump(self, usuario: str, senha: str, patrimonio: str) -> bool:
        try:
            for texto in (usuario, senha, patrimonio):
                pyautogui.write(texto, interval=0.1)
                pyautogui.press('enter')
                sleep(1)
        except:
            return False
        return True

    def ajuste_endereco(self, verificacao: bool = False) -> bool:
        if verificacao:
            try:
                for texto in ("1", "2", "1"):
                    pyautogui.write(texto, interval=0.1)
                    pyautogui.press('enter')
                    sleep(1)
            except:
                return False
            return True
        
    def ajuste_fisico(self, endereco: str = "", limpar: bool = True, unitizador: str = "") -> bool:
        try:
            limp = "S" if limpar == True else "N"
            for texto in (endereco, limp, unitizador):
                pyautogui.write(texto, interval=0.1)
                pyautogui.press('enter')
                sleep(1)
        except:
            return False
        return True
    
    def ajudar_itens(self, verificacao: bool = False) -> tuple:
        if verificacao:
            import pandas as pd
            file_path = 'Banco de dados.xlsx'
            excel_file = pd.ExcelFile(file_path)

            sheet_data = excel_file.parse('Ajuste Físico')
            qtde = excel_file.parse('Ajuste Físico')

            itens = sheet_data['Itens']
            quantidades = qtde['Qtde']

            return itens, quantidades
        return (), ()

    def loop_ajuste_item(self, item) -> None:
        pyautogui.write(f'{item}', interval=0.1)
        pyautogui.press('enter')
        sleep(0.5)

    def loop_ajuste_quantidade(self, quantidade) -> None:
        pyautogui.write(f'{quantidade}', interval=0.1)
        pyautogui.press('enter')
        sleep(0.5)

    def loop_ajuste_dual_codigo(self, item):
        analise = AnaliseImg(texto_alvo="")
        numero = analise.verifica_mult(item=str(item))
        if numero:
            pyautogui.write(numero, interval=0.1)
            pyautogui.press('enter')
            sleep(0.5)
        return numero

    
    def loop_ajuste_multiplo_item(self) -> None:
        pyautogui.press('f8')
        sleep(0.5)

    def loop_ajuste_data(self, data: str) -> None:
        pyautogui.write(data, interval=0.1)
        pyautogui.press('enter')
        sleep(0.5)

    def loop_ajuste_quantidade_item(self, quantidade: str) -> None:
        pyautogui.press('f8')
        sleep(0.5)

        analise = AnaliseImg(texto_alvo="")
        unidade_detectada = analise.verifica_unidade(item=str(quantidade))
        print(f"Unidade detectada: {unidade_detectada}")

        if unidade_detectada:
            pyautogui.write(unidade_detectada, interval=0.1)
            pyautogui.press('enter')

        pyautogui.write(f'{quantidade}', interval=0.3)
        sleep(0.5)
        pyautogui.press('enter')
        sleep(0.5)

    def loop_ajuste_concluir(self) -> None:
        pyautogui.press('f3')
        sleep(0.5)
        pyautogui.press('enter')
        sleep(0.5)

    def loop_ajuste_mult(self) -> None:
        pyautogui.write("S")
        pyautogui.press('enter')
        sleep(0.5)

    def precisar_f6(self) -> None:
        pyautogui.press('f6')
        sleep(0.5)

    def precisar_enter(self) -> None:
        pyautogui.press('enter')
        sleep(0.5)

    def precisar_f1(self) -> None:
        pyautogui.press('f1')
        sleep(0.5)

class AutomacaoGUI_mult_UZ:
    def __init__(self, aplicativo: str = "Advantage Virtual Terminal"):
        self.aplicativo = aplicativo

    def login_Withjump(self, usuario: str, senha: str, patrimonio: str) -> bool:
        try:
            for texto in (usuario, senha, patrimonio):
                pyautogui.write(texto, interval=0.1)
                pyautogui.press('enter')
                sleep(1)
        except:
            return False
        return True

    def ajuste_endereco(self, verificacao: bool = False) -> bool:
        if verificacao:
            try:
                for texto in ("1", "2", "1"):
                    pyautogui.write(texto, interval=0.1)
                    pyautogui.press('enter')
                    sleep(1)
            except:
                return False
            return True
        
    def ajuste_fisico(self, endereco: str = "", limpar: bool = True, unitizador: str = "") -> bool:
        try:
            limp = "S" if limpar == True else "N"
            for texto in (endereco, limp, unitizador):
                pyautogui.write(texto, interval=0.1)
                pyautogui.press('enter')
                sleep(1)
        except:
            return False
        return True
    
    def ajudar_itens(self, verificacao: bool = False) -> tuple:
        if verificacao:
            import pandas as pd
            file_path = 'Banco de dados.xlsx'
            excel_file = pd.ExcelFile(file_path)

            sheet_data = excel_file.parse('Ajuste Físico Uz')
            qtde = excel_file.parse('Ajuste Físico Uz')
            uz = excel_file.parse('Ajuste Físico Uz')


            itens = sheet_data['Itens']
            quantidades = qtde['Qtde']
            unitizador = uz['Unitizador']

            return itens, quantidades, unitizador
        return (), (), ()

    def loop_ajuste_item(self, item) -> None:
        pyautogui.write(f'{item}', interval=0.1)
        pyautogui.press('enter')
        sleep(0.5)

    def loop_ajuste_quantidade(self, quantidade) -> None:
        pyautogui.write(f'{quantidade}', interval=0.1)
        pyautogui.press('enter')
        sleep(0.5)

    def loop_ajuste_dual_codigo(self, item):
        analise = AnaliseImg(texto_alvo="")
        numero = analise.verifica_mult(item=str(item))
        if numero:
            pyautogui.write(numero, interval=0.1)
            pyautogui.press('enter')
            sleep(0.5)
        return numero

    
    def loop_ajuste_multiplo_item(self) -> None:
        pyautogui.press('f8')
        sleep(0.5)

    def loop_ajuste_data(self, data: str) -> None:
        pyautogui.write(data, interval=0.1)
        pyautogui.press('enter')
        sleep(0.5)

    def loop_ajuste_quantidade_item(self, quantidade: str) -> None:
        pyautogui.press('f8')
        sleep(0.5)

        analise = AnaliseImg(texto_alvo="")
        unidade_detectada = analise.verifica_unidade(item=str(quantidade))
        print(f"Unidade detectada: {unidade_detectada}")

        if unidade_detectada:
            pyautogui.write(unidade_detectada, interval=0.1)
            pyautogui.press('enter')

        pyautogui.write(f'{quantidade}', interval=0.3)
        sleep(0.5)
        pyautogui.press('enter')
        sleep(0.5)

    def loop_ajuste_concluir(self) -> None:
        pyautogui.press('f3')
        sleep(0.5)
        pyautogui.press('enter')
        sleep(0.5)

    def loop_ajuste_mult(self) -> None:
        pyautogui.write("S")
        pyautogui.press('enter')
        sleep(0.5)

    def precisar_f6(self) -> None:
        pyautogui.press('f6')
        sleep(0.5)

    def precisar_enter(self) -> None:
        pyautogui.press('enter')
        sleep(0.5)

    def precisar_f1(self) -> None:
        pyautogui.press('f1')
        sleep(0.5)