from dataclasses import dataclass
import logging
from typing import Optional
from threading import Event

from init.BKP import AnaliseImg
from init.AutomacaoGUI import AutomacaoGUI, AutomacaoGUI_mult_UZ, MatarUnitizador
import pygetwindow as gw
import pyautogui
import time


class AutomationControl:
    """Controla pausa e parada da automação."""

    def __init__(self) -> None:
        self._pause_event = Event()
        self._stop_event = Event()
        self._pause_event.set()

    def pause(self) -> None:
        self._pause_event.clear()

    def resume(self) -> None:
        self._pause_event.set()

    def stop(self) -> None:
        self._stop_event.set()
        self._pause_event.set()  # garante que threads aguardando avancem

    def wait_if_paused(self) -> None:
        self._pause_event.wait()

    def should_stop(self) -> bool:
        return self._stop_event.is_set()


@dataclass
class ConfigAutomacao:
    usuario: str = ""
    senha: str = ""
    patrimonio: str = ""
    endereco: str = ""
    limpar: bool = True
    mult_Uz: bool = False
    devolucao: bool = False
    unitizador: str = ""
    data_ajuste: str = ""
    aplicativo: str = "Advantage Virtual Terminal"


def obter_config_padrao() -> ConfigAutomacao:
    return ConfigAutomacao()

class Servidor:
    def has_text_in_window(self, title: str, text: str) -> bool:
        analisador = AnaliseImg(texto_alvo=text)
        return analisador.verifica_texto()

class AutomateClient:
    def __init__(self, aplicativo: str = "Advantage Virtual Terminal"):
        self.servidor = Servidor()
        self.aplicativo = aplicativo

    def _focus_app(self) -> bool:
        titles = [t for t in gw.getAllTitles() if t.strip()]
        matches = [t for t in titles if self.aplicativo.lower() in t.lower()]
        if not matches:
            return False
        win = gw.getWindowsWithTitle(matches[0])[0]
        try:
            if win.isMinimized:
                win.restore()
            win.activate()
            time.sleep(0.2)
            return True
        except Exception:
            return False

    def verificar_login(self, texto: str) -> bool:
        self._focus_app()
        if self.servidor.has_text_in_window(self.aplicativo, texto):
            return True
        return False
    
    def verificar_erro(self, texto: str) -> bool:
        self._focus_app()
        if self.servidor.has_text_in_window(self.aplicativo, texto):
            return True
        return False

def executar_ajuste(
    config: ConfigAutomacao,
    logger: logging.Logger | None = None,
    control: AutomationControl | None = None,
) -> bool:
    logger = logger or logging.getLogger(__name__)

    servidor_auto = AutomateClient(config.aplicativo)
    gui = AutomacaoGUI(config.aplicativo)

    def _wait(stage: str) -> bool:
        if control:
            control.wait_if_paused()
            if control.should_stop():
                logger.info("Automação interrompida pelo usuário durante %s.", stage)
                return True
        return False

    if _wait("o início do processo"):
        return False

    if not servidor_auto.verificar_login("USUARIO"):
        logger.warning("Tela de login não detectada.")
        return False

    logger.info("Login detectado, tentando logar...")
    login_ok = gui.login_Withjump(usuario=config.usuario, senha=config.senha, patrimonio=config.patrimonio)

    if not login_ok:
        logger.error("Falha ao enviar credenciais de login.")
        return False

    if servidor_auto.verificar_erro("invalido"):
        logger.error("Erro de login detectado.")
        return False

    if _wait("o ajuste de endereço"):
        return False
    gui.ajuste_endereco(login_ok)
    logger.info("Ajuste de endereço realizado.")

    if _wait("o ajuste físico"):
        return False
    fisico = gui.ajuste_fisico(config.endereco, config.limpar, config.unitizador)

    if servidor_auto.verificar_erro("Editar"):
        logger.info("Solicitação de ajuste de comprimento detectada.")
        if hasattr(gui, "precisar_f6"):
            gui.precisar_f6()

    itens, quantidades = gui.ajudar_itens(fisico)
    for cont, (item, quantidade) in enumerate(zip(itens, quantidades), start=1):
        if _wait(f"o processamento do item {item}"):
            return False
        gui.loop_ajuste_item(item)
        logger.info("[%s] Processando item %s com quantidade %s", cont, item, quantidade)

        if servidor_auto.verificar_erro("ESCOLHA"):
            if _wait("a seleção da linha do item"):
                return False
            valor = gui.loop_ajuste_dual_codigo(item)
            logger.info("Linha de item %s selecionada -> número %s", item, valor or "não encontrado")

        if servidor_auto.verificar_erro("Item"):
            logger.info("Tela de múltiplos itens detectada.")
            gui.loop_ajuste_multiplo_item()

        if servidor_auto.verificar_erro("DATA"):
            if _wait("o preenchimento da data"):
                return False
            logger.info("Solicitação de data identificada.")
            gui.loop_ajuste_data(config.data_ajuste)
            if servidor_auto.verificar_erro("invalido"):
                logger.error("Erro ao processar data para o item %s.", item)
                return False

        if servidor_auto.verificar_erro("ProxUOM"):
            if _wait("a definição de unidade"):
                return False
            logger.info("Solicitação de unidade detectada.")
            gui.loop_ajuste_quantidade_item(str(quantidade))

        if servidor_auto.verificar_erro("QTDE"):
            logger.info("Solicitação de quantidade detectada.")
            if hasattr(gui, "loop_ajuste_mult"):
                gui.loop_ajuste_mult()

        if servidor_auto.verificar_erro("Editar"):
            logger.info("Requer confirmação via F6.")
            if hasattr(gui, "precisar_f6"):
                gui.precisar_f6()

    if servidor_auto.verificar_erro("Concluir"):
        if _wait("a confirmação final"):
            return False
        logger.info("Concluindo processo de ajuste.")
        if hasattr(gui, "loop_ajuste_concluir"):
            gui.loop_ajuste_concluir()

    if servidor_auto.verificar_erro("Editar") and hasattr(gui, "precisar_enter"):
        logger.info("Confirmando finalização.")
        gui.precisar_enter()

    logger.info("Processo finalizado.")
    return True

def executar_ajuste_mult_UZ(
    config: ConfigAutomacao,
    logger: logging.Logger | None = None,
    control: AutomationControl | None = None,
) -> bool:
    logger = logger or logging.getLogger(__name__)

    servidor_auto = AutomateClient(config.aplicativo)
    gui = AutomacaoGUI_mult_UZ(config.aplicativo)

    def _wait(stage: str) -> bool:
        if control:
            control.wait_if_paused()
            if control.should_stop():
                logger.info("Automação interrompida pelo usuário durante %s.", stage)
                return True
        return False

    if _wait("o início do processo"):
        return False

    if not servidor_auto.verificar_login("USUARIO"):
        logger.warning("Tela de login não detectada.")
        return False
    logger.info("Mult UZ detectada.")
    logger.info("Login detectado, tentando logar...")
    login_ok = gui.login_Withjump(usuario=config.usuario, senha=config.senha, patrimonio=config.patrimonio)

    if not login_ok:
        logger.error("Falha ao enviar credenciais de login.")
        return False

    if servidor_auto.verificar_erro("invalido"):
        logger.error("Erro de login detectado.")
        return False

    if _wait("o ajuste de endereço"):
        return False
    gui.ajuste_endereco(login_ok)
    logger.info("Ajuste de endereço realizado.")

    itens, quantidades, unitizadores = gui.ajudar_itens(True)

    dados = [
        (str(uz).strip(), item, quantidade)
        for item, quantidade, uz in zip(itens, quantidades, unitizadores)
    ]

    if not dados:
        logger.warning("Nenhum item encontrado para processamento em modo Multi UZ.")
        return False

    processed = 0

    def processar_unitizador(unit: str, itens_unit: list[tuple]) -> bool:
        nonlocal processed

        if _wait("o ajuste físico"):
            return False
        logger.info("Atualizando ajuste físico para unitizador %s", unit or "<vazio>")
        if not gui.ajuste_fisico(config.endereco, config.limpar, unit):
            logger.error("Falha ao ajustar físico para o unitizador %s.", unit or "<vazio>")
            return False

        if servidor_auto.verificar_erro("Editar"):
            logger.info("Solicitação de ajuste de comprimento detectada para unitizador %s.", unit or "<vazio>")
            if hasattr(gui, "precisar_f6"):
                gui.precisar_f6()

        for item, quantidade in itens_unit:
            processed += 1
            if _wait(f"o processamento do item {item}"):
                return False
            gui.loop_ajuste_item(item)
            logger.info(
                "[%s] Processando item %s com quantidade %s (unitizador %s)",
                processed,
                item,
                quantidade,
                unit or "<vazio>",
            )

            if servidor_auto.verificar_erro("ESCOLHA"):
                if _wait("a seleção da linha do item"):
                    return False
                valor = gui.loop_ajuste_dual_codigo(item)
                logger.info("Linha de item %s selecionada -> número %s", item, valor or "não encontrado")

            if servidor_auto.verificar_erro("Item"):
                logger.info("Tela de múltiplos itens detectada.")
                gui.loop_ajuste_multiplo_item()

            if servidor_auto.verificar_erro("DATA"):
                if _wait("o preenchimento da data"):
                    return False
                logger.info("Solicitação de data identificada.")
                gui.loop_ajuste_data(config.data_ajuste)
                if servidor_auto.verificar_erro("invalido"):
                    logger.error("Erro ao processar data para o item %s.", item)
                    return False

            if servidor_auto.verificar_erro("ProxUOM"):
                if _wait("a definição de unidade"):
                    return False
                logger.info("Solicitação de unidade detectada.")
                gui.loop_ajuste_quantidade_item(str(quantidade))

            if servidor_auto.verificar_erro("QTDE"):
                logger.info("Solicitação de quantidade detectada.")
                if hasattr(gui, "loop_ajuste_mult"):
                    gui.loop_ajuste_mult()

            if servidor_auto.verificar_erro("Editar"):
                logger.info("Requer confirmação via F6.")
                if hasattr(gui, "precisar_f6"):
                    gui.precisar_f6()

        logger.info("Unitizador %s concluído. Finalizando bloco.", unit or "<vazio>")
        if hasattr(gui, "loop_ajuste_concluir"):
            gui.loop_ajuste_concluir()
        if hasattr(gui, "precisar_enter"):
            gui.precisar_enter()
        if hasattr(gui, "precisar_f1"):
            gui.precisar_f1()

        return True

    bloco_atual: list[tuple] = []
    unit_atual = dados[0][0]

    for unit, item, quantidade in dados:
        if unit != unit_atual:
            if bloco_atual:
                if not processar_unitizador(unit_atual, bloco_atual):
                    return False
            bloco_atual = []
            unit_atual = unit
        bloco_atual.append((item, quantidade))

    if bloco_atual:
        if not processar_unitizador(unit_atual, bloco_atual):
            return False

    logger.info("Processo finalizado.")
    return True

def executar_matar_UZ(
    config: ConfigAutomacao,
    logger: logging.Logger | None = None,
    control: AutomationControl | None = None,
) -> bool:
    logger = logger or logging.getLogger(__name__)

    servidor_auto = AutomateClient(config.aplicativo)
    gui = MatarUnitizador(config.aplicativo)

    def _wait(stage: str) -> bool:
        if control:
            control.wait_if_paused()
            if control.should_stop():
                logger.info("Automação interrompida pelo usuário durante %s.", stage)
                return True
        return False

    if _wait("o início do processo"):
        return False

    if not servidor_auto.verificar_login("USUARIO"):
        logger.warning("Tela de login não detectada.")
        return False
    logger.info("Modo devolução selecionado.")
    logger.info("Login detectado, tentando logar...")
    login_ok = gui.login_Withjump(usuario=config.usuario, senha=config.senha, patrimonio=config.patrimonio)

    if not login_ok:
        logger.error("Falha ao enviar credenciais de login.")
        return False

    if servidor_auto.verificar_erro("invalido"):
        logger.error("Erro de login detectado.")
        return False

    if _wait("o ajuste de endereço"):
        return False
    
    gui.coleta_dirigida(login_ok)
    logger.info("Coleta dirigida realizada.")

    gui.alocar_endereco(config.endereco)
    logger.info("Endereço alocado.")

    gui.alocar_Unitizador(config.unitizador)
    logger.info("Unitizador alocado.")

    gui.definir_uz_sem_apanha(config.data_ajuste)
    if gui.uz_semap:
        logger.info("UZ sem apanha definida: %s", gui.uz_semap)
    else:
        logger.warning("Nenhum valor informado para UZ sem apanha; campo ficará em branco.")

    validador_de_conclusao = False
    inicio_espera = time.monotonic()
    while not validador_de_conclusao:
        if _wait("a preparação da devolução"):
            return False
        if time.monotonic() - inicio_espera > 60:
            logger.error("Tempo limite ao aguardar a tela de conclusão.")
            return False
        if servidor_auto.verificar_erro("Concluir"):
            validador_de_conclusao = True
        else:
            time.sleep(0.5)

    gui.precisar_f3(validador_de_conclusao)
    logger.info("Processo de devolução iniciado.")

    itens, enderecos = gui.ajudar_itens(True)
    for cont, (item, endereco) in enumerate(zip(itens, enderecos), start=1):
        if _wait(f"o processamento do item {item}"):
            return False
        if cont < len(itens):  # se for o ultimo item não escrever esta parte
            gui.loop_matar_item(item)
            logger.info("[%s] Processando item %s com endereço %s", cont, item, endereco)
            time.sleep(0.5)

        if servidor_auto.verificar_erro("ESCOLHA"):
            if _wait("a seleção da linha do item"):
                return False
            valor = gui.loop_ajuste_dual_codigo(item)
            logger.info("Linha de item %s selecionada -> número %s", item, valor or "não encontrado")

        gui.loop_matar_endereco(endereco)
        logger.info("Endereço %s processado para o item %s", endereco, item)
        time.sleep(1)

        if servidor_auto.verificar_erro("ProxUOM"):
            gui.precisar_f4()
            time.sleep(0.3)
        if servidor_auto.verificar_erro("destino"):
            if gui.uz_semap:
                logger.info("Confirmando devolução do item %s para a UZ %s", item, gui.uz_semap)
                gui.localizar_uz_deixar()
            else:
                logger.warning("Solicitada confirmação de destino, mas UZ sem apanha está vazia.")

    logger.info("Processo finalizado.")
    gui.precisar_enter()
    return True 


def main(config: ConfigAutomacao | None = None) -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(message)s")
    cfg = config or obter_config_padrao()
    if cfg.devolucao:
        executor = executar_matar_UZ
    else:
        executor = executar_ajuste_mult_UZ if cfg.mult_Uz else executar_ajuste
    executor(cfg)


if __name__ == "__main__":
    main()