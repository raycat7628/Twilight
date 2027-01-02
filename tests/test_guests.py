import unittest

from twilightpair import devices, guests


class GuestTest(unittest.TestCase):
    def test_expel_only_touches_the_new_guest(self):
        peers = {"a": {"ShareeNode": True, "TailscaleIPs": ["100.0.0.1"]},
                 "b": {"ShareeNode": True, "TailscaleIPs": ["100.0.0.2"]}}
        removed, calls = [], []

        class Sunshine:
            def cerrar_app(self):
                pass

            def clientes(self):
                return [{"uuid": ip, "name": devices.etiqueta("pc", ip)}
                        for ip in ("100.0.0.1", "100.0.0.2", "100.0.0.3")]

            def desemparejar(self, uuid):
                removed.append(uuid)
                peers.pop("b", None)

        session = {"invite": "i", "before": ["100.0.0.1"]}
        warning = guests.expel(session, "t", Sunshine(), lambda: {"Peer": dict(peers)},
                               lambda *a, **k: calls.append((a, k)))
        self.assertEqual(warning, "")
        self.assertEqual(removed, ["100.0.0.2"])
        self.assertEqual(calls[0][1], {"method": "DELETE"})


if __name__ == "__main__":
    unittest.main()
