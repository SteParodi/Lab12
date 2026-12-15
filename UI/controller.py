import flet as ft
from UI.view import View
from model.model import Model


class Controller:
    def __init__(self, view: View, model: Model):
        self._view = view
        self._model = model

    def _popola_dropdown_magazzini(self):
        nodi = self._model.get_nodes()
        opzioni = [
            ft.dropdown.Option(key=str(n), text=self._model.get_label_magazzino(n))
            for n in nodi
        ]
        self._view.dd_partenza.options = opzioni
        self._view.dd_arrivo.options = list(opzioni)
        self._view.dd_partenza.value = None
        self._view.dd_arrivo.value = None

    def handle_grafo(self, e):
        """Callback per il pulsante 'Crea Grafo'."""
        try:
            anno = int(self._view.txt_anno.value)
        except (ValueError, TypeError):
            self._view.show_alert("Inserisci un numero valido per l'anno.")
            return
        if anno < 1950 or anno > 2024:
            self._view.show_alert("Anno fuori intervallo (1950-2024).")
            return

        self._model.build_weighted_graph(anno)
        self._popola_dropdown_magazzini()

        self._view.lista_visualizzazione_1.controls.clear()
        self._view.lista_visualizzazione_1.controls.append(
            ft.Text(
                f"Grafo calcolato: {self._model.G.number_of_nodes()} nodi, {self._model.G.number_of_edges()} archi"
            )
        )
        min_p, max_p = self._model.get_edges_weight_min_max()
        if min_p is None:
            self._view.lista_visualizzazione_1.controls.append(ft.Text("Nessuna rotta fino all'anno indicato."))
        else:
            self._view.lista_visualizzazione_1.controls.append(
                ft.Text(f"Peso min: {min_p:.2f}, Peso max: {max_p:.2f}")
            )
        self._view.page.update()

    def handle_conta_archi(self, e):
        """Callback per il pulsante 'Conta Archi'."""
        if getattr(self._model, "G", None) is None or self._model.G.number_of_nodes() == 0:
            self._view.show_alert("Crea prima il grafo.")
            return

        try:
            soglia = float(self._view.txt_soglia.value)
        except (ValueError, TypeError):
            self._view.show_alert("Inserisci un numero valido per la soglia.")
            return

        min_p, max_p = self._model.get_edges_weight_min_max()
        if min_p is None:
            self._view.show_alert("Crea prima il grafo.")
            return
        if soglia < min_p or soglia > max_p:
            self._view.show_alert(f"Soglia fuori range ({min_p:.2f}-{max_p:.2f})")
            return

        minori, maggiori = self._model.count_edges_by_threshold(soglia)
        self._view.lista_visualizzazione_2.controls.clear()
        self._view.lista_visualizzazione_2.controls.append(
            ft.Text(f"Archi < {soglia}: {minori}, Archi > {soglia}: {maggiori}")
        )
        self._view.page.update()

    def handle_cammino_minimo(self, e):
        """Callback per il pulsante 'Cammino Minimo'."""
        if getattr(self._model, "G", None) is None or self._model.G.number_of_nodes() == 0:
            self._view.show_alert("Crea prima il grafo.")
            return

        try:
            soglia = float(self._view.txt_soglia.value)
        except (ValueError, TypeError):
            self._view.show_alert("Inserisci una soglia numerica valida.")
            return

        min_p, max_p = self._model.get_edges_weight_min_max()
        if min_p is None or soglia < min_p or soglia > max_p:
            self._view.show_alert(f"Soglia fuori range ({min_p:.2f}-{max_p:.2f})")
            return

        if not self._view.dd_partenza.value or not self._view.dd_arrivo.value:
            self._view.show_alert("Seleziona sia il magazzino di partenza che quello di arrivo.")
            return

        # Converte la chiave del dropdown al tipo del nodo nel grafo (int se i nodi sono int)
        sample_node = next(iter(self._model.G.nodes()))
        start = int(self._view.dd_partenza.value) if isinstance(sample_node, int) else self._view.dd_partenza.value
        end = int(self._view.dd_arrivo.value) if isinstance(sample_node, int) else self._view.dd_arrivo.value

        archi_nx = self._model.get_shortest_path_networkx(start, end, soglia)
        archi_rec = self._model.get_shortest_path_recursive(start, end, soglia)

        self._view.lista_visualizzazione_3.controls.clear()

        if not archi_nx and not archi_rec:
            self._view.lista_visualizzazione_3.controls.append(
                ft.Text("Nessun cammino valido trovato con peso > soglia e almeno 2 archi.")
            )
            self._view.page.update()
            return

        archi_scelti = archi_nx if archi_nx else archi_rec
        sequenza_nodi = [archi_scelti[0][0]] + [v for _, v, _ in archi_scelti]
        peso_totale = sum(w for _, _, w in archi_scelti)

        self._view.lista_visualizzazione_3.controls.append(
            ft.Text(f"Sequenza magazzini: {' -> '.join(str(n) for n in sequenza_nodi)}")
        )
        for u, v, w in archi_scelti:
            self._view.lista_visualizzazione_3.controls.append(
                ft.Text(f"Arco: {self._model.get_label_magazzino(u)} -> {self._model.get_label_magazzino(v)} | Peso: {w:.2f}")
            )
        self._view.lista_visualizzazione_3.controls.append(
            ft.Text(f"Peso totale (NetworkX: {sum(w for _, _, w in archi_nx):.2f}, Ricorsivo: {sum(w for _, _, w in archi_rec):.2f}) -> {peso_totale:.2f}")
        )
        self._view.page.update()