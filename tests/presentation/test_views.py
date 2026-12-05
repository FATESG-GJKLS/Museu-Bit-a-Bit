"""Testes de widgets declarativos, renderizadores de oficinas e vistas HTML."""

import unittest

from game.domain.exhibits import create_default_registry
from game.domain.visit import VisitSession
from game.presentation.boards import create_default_board_registry
from game.presentation.views import MuseumView, render_visit
from game.presentation.widgets import (
    ActionButton,
    Element,
    Fragment,
    PhotoFigure,
    ProgressBar,
    Raw,
    RoomArtwork,
    RoomStepper,
    Tag,
    Text,
)


class WidgetTestCase(unittest.TestCase):
    """Verifica serialização, composição e acessibilidade dos widgets HTML."""

    def test_text_and_button_escape_untrusted_content(self) -> None:
        """Escapa conteúdo e rótulos inseridos em texto e botões."""
        self.assertEqual(Text('<tag attr="x"> &').render(), "&lt;tag attr=&quot;x&quot;&gt; &amp;")
        rendered = ActionButton("open", '<Abrir "agora">').render()
        self.assertIn('aria-label="&lt;Abrir &quot;agora&quot;&gt;"', rendered)
        self.assertIn("&lt;Abrir &quot;agora&quot;&gt;", rendered)

    def test_elements_fragments_and_raw_markup_compose_as_expected(self) -> None:
        """Compõe elementos e fragmentos, omitindo atributos ausentes ou falsos."""
        rendered = Fragment(
            Element("img", attrs={"alt": '"foto"', "hidden": True, "title": None}, void=True),
            Raw("<b>trusted</b>"),
        ).render()
        self.assertEqual(rendered, '<img alt="&quot;foto&quot;" hidden><b>trusted</b>')

    def test_progress_bar_and_room_stepper_expose_accessible_state(self) -> None:
        """Expõe progresso e etapa atual por meio dos atributos acessíveis."""
        progress = ProgressBar(3, 10, 'Visita "atual"').render()
        self.assertIn('aria-label="Visita &quot;atual&quot;"', progress)
        self.assertIn('aria-valuenow="3"', progress)
        self.assertIn("width:30%", progress)

        steps = RoomStepper("result").render()
        self.assertEqual(steps.count('aria-current="step"'), 1)
        self.assertIn("aria-current=\"step\">3. Resultado", steps)
        self.assertIn("room-step done", steps)

    def test_photo_figure_selects_local_fallback_or_historical_source(self) -> None:
        """Seleciona fallback local, URL local ou endereço histórico conforme a figura."""
        fallback = PhotoFigure("", "Legenda", 1).render()
        self.assertIn(RoomArtwork(1).render(), fallback)
        self.assertIn("<figcaption>Legenda</figcaption>", fallback)

        local = PhotoFigure("/assets/web/images/galeria.webp", "Galeria", 1).render()
        self.assertIn('src="/assets/web/images/galeria.webp"', local)
        self.assertIn("data-fallback=", local)

        historical = PhotoFigure("Example image.jpg", "Imagem", 1).render()
        self.assertIn("https://upload.wikimedia.org/wikipedia/commons/thumb/", historical)
        self.assertIn("Example_image.jpg", historical)

    def test_tag_escapes_text_unless_explicitly_trusted(self) -> None:
        """Escapa o texto da tag, salvo quando a marcação é explicitamente confiável."""
        self.assertEqual(Tag("<época>").render(), '<span class="tag">&lt;época&gt;</span>')
        self.assertEqual(Tag("<b>época</b>", raw=True).render(), '<span class="tag"><b>época</b></span>')


class BoardRendererTestCase(unittest.TestCase):
    """Valida o renderizador polimórfico das dez oficinas do museu."""

    def test_all_ten_exhibits_render_stage_and_result(self) -> None:
        """Renderiza palco e resultado para cada tipo de oficina registrado."""
        exhibits = create_default_registry()
        renderers = create_default_board_registry()

        for room_number in range(1, 11):
            with self.subTest(room_number=room_number):
                exhibit = exhibits.for_room(room_number)
                renderer = renderers.for_kind(exhibit.kind)
                state = exhibit.initial_state()
                stage = renderer.render_stage(state, exhibit)
                result = renderer.render_result(state, exhibit)

                self.assertTrue(stage)
                self.assertTrue(result)
                self.assertIn("data-act", stage)

    def test_unknown_exhibit_kind_is_not_silently_rendered(self) -> None:
        """Propaga KeyError ao solicitar um tipo de oficina inexistente."""
        renderers = create_default_board_registry()
        with self.assertRaises(KeyError):
            renderers.for_kind(999)


class PresentationViewsTestCase(unittest.TestCase):
    """Confere o HTML das páginas produzidas pela vista do museu."""

    def setUp(self) -> None:
        """Prepara uma vista e uma sessão novas para cada caso."""
        self.view = MuseumView()
        self.session = VisitSession.create()

    def session_on_page(self, page: str, *, room: int = 1, **changes) -> VisitSession:
        """Cria uma sessão de teste em uma página específica sem mutar a original."""
        data = self.session.to_dict()
        data.update(page=page, room=room, **changes)
        return VisitSession(data)

    def test_home_map_intro_and_game_views_render_expected_controls(self) -> None:
        """Verifica conteúdo principal e ações das telas home, mapa, intro e jogo."""
        home = self.view.render(self.session)
        self.assertIn("Museu Bit a Bit", home)
        self.assertIn("▶ Jogar", home)

        map_session = self.session.apply("map")
        map_html = self.view.render(map_session)
        self.assertIn("Corredor das invenções", map_html)
        self.assertEqual(map_html.count('class="station '), 10)
        self.assertIn('aria-valuenow="0"', map_html)

        intro_session = map_session.apply("room/0")
        intro_html = self.view.render(intro_session)
        self.assertIn("Jogar →", intro_html)
        self.assertIn("room-stepper", intro_html)
        self.assertIn("Conversar com a guia", intro_html)

        game_html = self.view.render(intro_session.apply("start"))
        self.assertIn("class=\"work\"", game_html)
        self.assertIn("class=\"readout\"", game_html)
        self.assertIn("Voltar ao corredor", game_html)

    def test_hint_replaces_game_readout_and_is_escaped(self) -> None:
        """Mostra o aviso escapado e evita duplicar a leitura da oficina."""
        session = self.session_on_page("game", hint='<não "perca">', mistake=True)

        rendered = self.view.render(session)

        self.assertIn('<p class="hint mistake" role="status">', rendered)
        self.assertIn("&lt;não &quot;perca&quot;&gt;", rendered)
        self.assertNotIn('class="readout"', rendered)

    def test_other_visit_pages_render_their_primary_content(self) -> None:
        """Confere conteúdo essencial de resultado, história, guia, ajustes e reinício."""
        result = self.view.render(self.session_on_page("result"))
        self.assertIn("Concluir", result)
        self.assertIn("room-stepper", result)

        learn = self.view.render(self.session_on_page("learn"))
        self.assertIn("Carimbar selo", learn)
        self.assertIn("<dl>", learn)

        intro = self.session.apply("map").apply("room/0")
        guide = self.view.render(intro.apply("talk"))
        self.assertIn("No Brasil", guide)
        self.assertIn("Voltar à sala", guide)

        settings = self.view.render(self.session.apply("settings"))
        self.assertIn("Texto ampliado · desligado", settings)
        self.assertIn('aria-pressed="false"', settings)

        reset = self.view.render(self.session.apply("settings").apply("reset"))
        self.assertIn("Reiniciar a visita?", reset)
        self.assertIn("Apagar e recomeçar", reset)

    def test_completed_passport_and_functional_render_helper(self) -> None:
        """Renderiza certificado com dez selos e valida o atalho funcional."""
        completed_session = self.session_on_page(
            "complete", stamps=list(range(1, 11))
        )

        rendered = self.view.render(completed_session)
        self.assertIn("Passaporte Completo", rendered)
        self.assertIn("Certificado de Visita", rendered)
        self.assertEqual(rendered.count('class="passport-stamp"'), 10)
        self.assertIn("Imprimir / Salvar certificado", rendered)

        self.assertEqual(render_visit(self.session, self.view), self.view.render(self.session))


if __name__ == "__main__":
    unittest.main()
