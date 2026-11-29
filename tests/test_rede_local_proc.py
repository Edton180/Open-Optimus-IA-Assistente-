"""rede_local funciona no Linux sem os comandos ip e arp (lê /proc/net/arp)."""
from optimus.tools import casa


def test_sem_ip_nem_arp_le_proc(monkeypatch):
    monkeypatch.setattr(casa, "sistema", lambda: "linux")
    monkeypatch.setattr(casa.shutil, "which", lambda nome: None)
    tabela = ("IP address       HW type     Flags       HW address            Mask     Device\n"
              "192.168.0.10     0x1         0x2         aa:bb:cc:dd:ee:01     *        wlan0\n")
    monkeypatch.setattr(casa.Path, "read_text", lambda self, **kw: tabela)
    assert casa.rede_local(None) == {"total": 1, "itens": [{"nome": "192.168.0.10",
                                                             "mac": "aa:bb:cc:dd:ee:01"}]}


def test_sem_nada_explica_o_que_instalar(monkeypatch):
    monkeypatch.setattr(casa, "sistema", lambda: "linux")
    monkeypatch.setattr(casa.shutil, "which", lambda nome: None)

    def falha(self, **kw):
        raise OSError("sem /proc")

    monkeypatch.setattr(casa.Path, "read_text", falha)
    assert "iproute2" in casa.rede_local(None)["erro"]
