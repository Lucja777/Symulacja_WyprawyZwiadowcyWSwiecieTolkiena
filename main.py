"""
main.py

Symulator wyprawy Zwiadowcy po dwuwymiarowym świecie fantasy inspirowanym
klimatem książek Tolkiena.

Program spełnia następujące założenia:
- działa jako aplikacja uruchamiana poleceniem: python main.py,
- pobiera od użytkownika parametry początkowe wyprawy,
- używa współrzędnych x, y oraz kąta ruchu w stopniach,
- prowadzi symulację w kolejnych krokach,
- zarządza zasobami bohatera: jedzeniem, piciem, strzałami, dukatami,
  zdrowiem, wytrzymałością i energią witalną,
- zawiera pogodę, losowe zdarzenia, elementy świata, handel, polowanie,
  spotkania z postaciami i zwierzętami, zasadzki orków, walki z potworami,
  spotkanie z leśnymi elfami oraz możliwość oswojenia konia,
- wypisuje cały przebieg wyprawy w terminalu,
- rysuje prostą trasę w oknie turtle,
- na końcu wypisuje raport i pozwala uruchomić wyprawę ponownie.

Użyte biblioteki należą do biblioteki standardowej Pythona 3.11:
- dataclasses
- math
- random
- time
- turtle
- typing
"""

from __future__ import annotations

from dataclasses import dataclass, field
import math
import random
import time
import turtle
from typing import Dict, List, Optional, Tuple


# -----------------------------------------------------------------------------
# Stałe programu
# -----------------------------------------------------------------------------

PELNA_WARTOSC_PRZETRWANIA = 100
DOMYSLNE_PUNKTY_PRZYDZIALU = 35
DOMYSLNA_ILOSC_DUKATOW_NA_POCZATKU = 20
ODLEGLOSC_DO_CELU = 3.0
PROG_ELIKSIRU_RATUNKOWEGO = 10
PROG_WYWOLANIA_AKCJI_RATUNKOWEJ = 20

# Zaplanowane zdarzenia specjalne wprowadzające dodatkowe utrudnienia trasy.
# Kroki losowane są na początku wyprawy, a krok 101 jest stałym spotkaniem elfów.
SPOTKANIE_Z_ELFEM = 101
MINIMALNA_ZASADZKA_ORKOW = 20
MAKSYMALNA_ZASADZKA_ORKOW = 40
MINIMALNY_PIERWSZY_KROK_POTWORA = 50
MAKSYMALNY_PIERWSZY_KROK_POTWORA = 100
MINIMALNY_DRUGI_KROK_POTWORA = 200
MAKSYMALNY_DRUGI_KROK_POTWORA = 250

# Jeżeli bohater znajdzie się blisko ważnej, jeszcze nieodwiedzonej lokacji,
# traktuje ją jako tymczasowy cel marszu. Dojście do lokacji wymaga zejścia
# poniżej 3 jednostek od jej środka.
ZASIEG_WYKRYWANIA_LOKALIZACJI = 40.0
ZASIEG_DOTARCIA_DO_LOKALIZACJI = 3.0

# Automatyczna korekcja kierunku nie następuje już co krok, tylko co piąty krok.
ODSTEP_MIEDZY_KOREKTAMI_POLOZENIA = 5

# Wartość 0 oznacza wybór: „aż do skutku”, czyli bez zwykłego limitu kroków.
LIMIT_KROKOW = 0

# Zabezpieczenie techniczne chroni program przed przypadkową nieskończoną pętlą,
# gdy użytkownik wybierze tryb „aż do skutku”, a bohater bardzo długo nie dotrze
# do celu i jednocześnie nie utraci parametrów przeżyciowych.
TECHNICZNY_LIMIT_KROKOW = 1000

# Bohater bez konia może przenosić najwyżej 50 porcji jedzenia i 50 porcji picia.
# Po oswojeniu konia juki zwiększają ten limit do 100 porcji każdego z tych zasobów.
PODSTAWOWA_POJEMNOSC_WODY_I_JEDZENIA = 50
KON_POJEMNOSC_WODY_I_JEDZENIA = 100

# Pogoda zmienia się wewnętrznie według poziomu trudności.
# Dokładny krok następnej zmiany nie jest wypisywany użytkownikowi.
MINIMALNY_ODSTEP_ZMIAN_POGODY = 4
MAKSYMALNY_ODSTEP_ZMIAN_POGODY = 5

# Poziom trudności wpływa na zużycie zasobów, liczbę kroków i ryzyko zdarzeń.
USTAWIENIA_TRUDNOSCI: Dict[str, Dict[str, float]] = {
    "latwy": {
        "konsumpcja": 0.80,
        "niebezpieczenstwo": 0.75,
        "wspolczynnik_krokow": 1.20,
        "wspolczynnik_punktacji": 1.00,
        "minimalny_interwal_pomiaru_pogody": 6,
        "maksymalny_interwal_pomiaru_pogody": 8,
        "prawdopodobienstwo_wystapienia_zdarzenia_niepozadanego": 0.08,
    },
    "normalny": {
        "konsumpcja": 1.00,
        "niebezpieczenstwo": 1.00,
        "wspolczynnik_krokow": 1.00,
        "wspolczynnik_punktacji": 1.20,
        "minimalny_interwal_pomiaru_pogody": 4,
        "maksymalny_interwal_pomiaru_pogody": 5,
        "prawdopodobienstwo_wystapienia_zdarzenia_niepozadanego": 0.16,
    },
    "trudny": {
        "konsumpcja": 1.30,
        "niebezpieczenstwo": 1.30,
        "wspolczynnik_krokow": 0.85,
        "wspolczynnik_punktacji": 1.50,
        "minimalny_interwal_pomiaru_pogody": 3,
        "maksymalny_interwal_pomiaru_pogody": 4,
        "prawdopodobienstwo_wystapienia_zdarzenia_niepozadanego": 0.30,
    },
}

# Typ terenu wpływa na prędkość i zużycie sił.
USTAWIENIA_TERENU: Dict[str, Dict[str, float]] = {
    "rowniny rohanu": {"speed": 1.05, "koszt_wytrzymalosci": 0.90},
    "lasy mirkwood": {"speed": 0.85, "koszt_wytrzymalosci": 1.10},
    "gory mgliste": {"speed": 0.70, "koszt_wytrzymalosci": 1.35},
    "martwe bagna": {"speed": 0.75, "koszt_wytrzymalosci": 1.30},
}

# Pogoda jest losowana i zmieniana w trakcie wyprawy.
USTAWIENIA_POGODY: Dict[str, Dict[str, float]] = {
    "pogodne niebo": {"speed": 1.00, "koszt_wytrzymalosci": 1.00, "koszt_wody": 1.00},
    "lekki deszcz": {"speed": 0.90, "koszt_wytrzymalosci": 1.05, "koszt_wody": 0.85},
    "gesta mgla": {"speed": 0.78, "koszt_wytrzymalosci": 1.10, "koszt_wody": 0.95},
    "wichura": {"speed": 0.82, "koszt_wytrzymalosci": 1.20, "koszt_wody": 1.05},
    "burza": {"speed": 0.62, "koszt_wytrzymalosci": 1.40, "koszt_wody": 0.90},
    "zimny snieg": {"speed": 0.70, "koszt_wytrzymalosci": 1.30, "koszt_wody": 1.00},
}

CELE_MISJI = {
    "poselstwo do rivendell": "Dostarcz zaszyfrowaną wiadomość Elrondowi.",
    "zwiad w morii": "Zbadaj dawny trakt krasnoludów i wróć z wieściami.",
    "ziola dla gondoru": "Dotrzyj do zielarskiego posterunku i odnajdź lecznicze zioła.",
    "tropienie golluma": "Podążaj śladem Golluma, unikając pułapek i złodziei.",
    "wlasny cel": "Sam wybierasz współrzędne celu wyprawy.",
}

# Imiona pozytywnych bohaterów są trzymane w jednej puli, aby spotkania
# na trasie nie powtarzały ciągle tych samych postaci. Program zapisuje,
# kogo bohater już spotkał i przy kolejnych spotkaniach wybiera nowe imię,
# dopóki pula nie zostanie wyczerpana.
PULA_IMION_POZYTYWNYCH_BOHATEROW = [
    "Gandalf",
    "Aragorn",
    "Legolas",
    "Sam",
    "Frodo",
    "Faramir",
    "Éomer",
    "Éowina",
    "Elrond",
    "Glorfindel",
    "Radagast",
    "Gimli",
    "Balin",
]

IMIONA_RATOWNICZYCH_STRAZNIKOW = ["Halbarad", "Beregond", "Damrod", "Mablung"]
IMIONA_RATOWNICZYCH_KRASNALI = ["Balin", "Dwalin", "Bofur", "Ori"]


# -----------------------------------------------------------------------------
# Klasy danych
# -----------------------------------------------------------------------------

@dataclass
class Zasoby:
    """
    Przechowuje wszystkie zasoby bohatera.

    jedzenie, woda i strzaly są zasobami zużywalnymi.
    dukaty służą do handlu w chatach i gospodach.
    zdrowie, wytrzymalosc i witalnosc są parametrami przeżyciowymi bohatera.
    """

    jedzenie: int
    woda: int
    strzaly: int
    dukaty: int = DOMYSLNA_ILOSC_DUKATOW_NA_POCZATKU
    zdrowie: int = PELNA_WARTOSC_PRZETRWANIA
    wytrzymalosc: int = PELNA_WARTOSC_PRZETRWANIA
    witalnosc: int = PELNA_WARTOSC_PRZETRWANIA
    eliksir_zycia: int = 0
    eliksir_wytrzymalosci: int = 0
    eliksir_witalnosci: int = 0

    def kopia(self) -> Dict[str, int]:
        """
        Zwraca kopię bieżącego stanu zasobów.

        Kopia jest używana w raporcie kroku, aby porównać zasoby przed
        wykonaniem ruchu i po zakończeniu zdarzeń.
        """
        return {
            "jedzenie": self.jedzenie,
            "picie": self.woda,
            "strzaly": self.strzaly,
            "dukaty": self.dukaty,
            "zdrowie": self.zdrowie,
            "wytrzymalosc": self.wytrzymalosc,
            "witalnosc": self.witalnosc,
            "eliksir_zdrowia": self.eliksir_zycia,
            "eliksir_wytrzymalosci": self.eliksir_wytrzymalosci,
            "eliksir_witalnosci": self.eliksir_witalnosci,
        }

    def jest_zywy(self) -> bool:
        """
        Sprawdza, czy bohater ma jeszcze zasoby przeżyciowe.

        Wyprawa kończy się porażką, gdy zdrowie, wytrzymałość albo witalność
        spadną do zera lub poniżej zera.
        """
        return self.zdrowie > 0 and self.wytrzymalosc > 0 and self.witalnosc > 0

    def zacisk(self) -> None:
        """
        Ogranicza parametry do sensownych wartości.

        Zasoby zużywalne nie powinny spaść poniżej zera, a parametry życiowe
        nie powinny przekraczać 100 punktów.
        """
        self.jedzenie = max(0, self.jedzenie)
        self.woda = max(0, self.woda)
        self.strzaly = max(0, self.strzaly)
        self.dukaty = max(0, self.dukaty)
        self.zdrowie = min(PELNA_WARTOSC_PRZETRWANIA, max(0, self.zdrowie))
        self.wytrzymalosc = min(PELNA_WARTOSC_PRZETRWANIA, max(0, self.wytrzymalosc))
        self.witalnosc = min(PELNA_WARTOSC_PRZETRWANIA, max(0, self.witalnosc))
        self.eliksir_zycia = max(0, self.eliksir_zycia)
        self.eliksir_wytrzymalosci = max(0, self.eliksir_wytrzymalosci)
        self.eliksir_witalnosci = max(0, self.eliksir_witalnosci)


@dataclass
class Kon:
    """
    Opisuje konia, którego bohater może oswoić podczas wyprawy.

    Koń zwiększa prędkość marszu, ale trzeba dbać o jego zdrowie i wytrzymałość.
    Jeżeli bohater nie ma jedzenia lub picia, koń również zaczyna słabnąć.
    """

    nazwa: str
    zdrowie: int
    wytrzymalosc: int
    predkosc_bonusowa: float

    def kopia(self) -> Dict[str, int]:
        """
        Zwraca stan konia do wyświetlenia w terminalu i raporcie.
        """
        return {
            "zdrowie_konia": self.zdrowie,
            "wytrzymalosc_konia": self.wytrzymalosc,
            "premia_predkosci_%": int(self.predkosc_bonusowa * 100),
        }

    def zacisk(self) -> None:
        """
        Ogranicza zdrowie i wytrzymałość konia do zakresu 0-100.
        """
        self.zdrowie = min(PELNA_WARTOSC_PRZETRWANIA, max(0, self.zdrowie))
        self.wytrzymalosc = min(PELNA_WARTOSC_PRZETRWANIA, max(0, self.wytrzymalosc))

    def jest_zdrowy(self) -> bool:
        """
        Sprawdza, czy koń jest zdolny do dalszego marszu.
        """
        return self.zdrowie > 0 and self.wytrzymalosc > 0


@dataclass
class Bohater:
    """
    Przechowuje stan Zwiadowcy.

    x i y opisują pozycję w świecie dwuwymiarowym.
    kat opisuje kierunek marszu w stopniach.
    zasoby przechowuje zasoby bohatera.
    kon jest opcjonalny i pojawia się po udanym oswojeniu konia.
    nazwa_celu_lokalizacji zapamiętuje pobliską lokację, do której bohater
    chwilowo zmierza, zanim wróci do marszu na główny cel wyprawy.
    nazwy_osob_pomoc zapamiętuje parametry, które spadły poniżej 20
    i muszą zostać podciągnięte powyżej 50. Dzięki temu ratunek może
    trwać przez kilka kroków, ale w jednym kroku wykonywana jest tylko
    jedna akcja ratunkowa.
    zapamietaj_imona_bohaterow zapamiętuje imiona spotkanych bohaterów, aby kolejne
    pozytywne spotkania nie powtarzały ciągle tych samych postaci.
    wymuszone_kierunki_pozostale_kroki oraz powod_wymuszonego_kierunku opisują sytuację,
    w której bohater nie może sam korygować trasy, bo np. ucieka przed orkami
    albo idzie kierunkiem narzuconym przez leśne elfy.
    """

    nazwa: str
    x: float
    y: float
    kat: float
    zasoby: Zasoby
    kon: Optional[Kon] = None
    nazwa_celu_lokalizacji: Optional[str] = None
    nazwy_osob_pomoc: set[str] = field(default_factory=set)
    zapamietaj_imona_bohaterow: set[str] = field(default_factory=set)
    wymuszone_kierunki_pozostale_kroki: int = 0
    powod_wymuszonego_kierunku: str = ""

    def pozycja(self) -> Tuple[float, float]:
        """
        Zwraca aktualną pozycję bohatera jako krotkę (x, y).
        """
        return (self.x, self.y)

    def pozycja_tekst(self) -> str:
        """
        Zwraca pozycję w czytelnej formie tekstowej.
        """
        return f"({self.x:.1f}, {self.y:.1f})"


@dataclass
class ElementSwiata:
    """
    Opisuje element świata, który może wpłynąć na wyprawę.

    rodzaj określa rodzaj elementu, np. kupiec, odpoczynek, niebezpieczenstwo, kon, jedzenie,
    skarb lub skrot.
    promien mówi, jak blisko trzeba podejść, aby element został aktywowany.
    odwiedzone zabezpiecza przed wielokrotnym uruchomieniem tego samego zdarzenia.
    """

    nazwa: str
    rodzaj: str
    x: float
    y: float
    promien: float
    odwiedzone: bool = False

    def pozycja(self) -> Tuple[float, float]:
        """
        Zwraca pozycję elementu jako krotkę (x, y).
        """
        return (self.x, self.y)


@dataclass
class UstawieniaWyprawy:
    """
    Zbiera ustawienia wyprawy podane przez użytkownika.

    rozmiar_swiata oznacza, że świat ma granice od -rozmiar_swiata do +rozmiar_swiata
    na osi x oraz y.
    cel_x i cel_y opisują punkt docelowy misji.
    max_kroki jest limitem tur symulacji. Wartość 0 oznacza tryb
    „aż do skutku”, czyli wyprawa kończy się dopiero po dotarciu do celu,
    utracie parametrów przeżyciowych albo po technicznym limicie bezpieczeństwa.
    """

    nazwa_ekspedycji: str
    typ_misji: str
    typ_terenu: str
    trudnosc: str
    rozmiar_swiata: int
    max_kroki: int
    cel_x: float
    cel_y: float
    tryb_sterowania: str
    uzyj_turtle: bool
    punkty_alokacyjne: int = DOMYSLNE_PUNKTY_PRZYDZIALU


@dataclass
class RekordKroku:
    """
    Przechowuje najważniejsze informacje o pojedynczym kroku wyprawy.

    Obiekty RekordKroku są później używane do stworzenia raportu końcowego.
    Oprócz pozycji i zasobów zapisujemy także zmianę punktów, aby raport
    kroku pokazywał, za co bohater zyskał lub stracił wynik.
    """

    liczba_krokow: int
    akcja: str
    pozycja_przed: Tuple[float, float]
    pozycja_po: Tuple[float, float]
    zasoby_przed: Dict[str, int]
    zasoby_po: Dict[str, int]
    wydarzenia: List[str] = field(default_factory=list)
    wyjasnienie: str = ""
    wynik_przed: int = 0
    wynik_delta: int = 0
    wynik_po: int = 0
    wynik_szczegoly: List[str] = field(default_factory=list)


@dataclass
class SpotkanieCzarodzieja:
    """
    Opisuje zaplanowane spotkanie z nieprzychylnym czarodziejem.

    Spotkania są losowane na początku wyprawy. Gdy nadejdzie odpowiedni krok,
    czarodziej teleportuje bohatera do jednego ze zdefiniowanych punktów mapy,
    wymusza akcję w tym miejscu i pozwala kontynuować wyprawę od nowej pozycji.
    """

    liczba_krokow: int
    imie_czarodzieja: str
    nazwa_celu_podrozy: str
    rodzaj_celu_podrozy: str
    cel_podrozy_x: float
    cel_podrozy_y: float
    wywolane: bool = False


@dataclass
class SpotkanieKonia:
    """
    Opisuje zaplanowaną okazję spotkania dzikiego konia.

    Okazje są losowane na początku wyprawy w trzech przedziałach kroków.
    Każda z nich ma własne prawdopodobieństwo oswojenia konia.
    """

    liczba_krokow: int
    szansa_sukcesu: float
    deskrypcja: str
    wywolane: bool = False


@dataclass
class PozytywneSpotkanie:
    """
    Opisuje zaplanowane pozytywne spotkanie z bohaterem Tolkienowskim.

    Spotkanie jest losowane na początku wyprawy w przedziale 30-60 kroków.
    Dobór postaci zależy od misji i terenu, a bonusy mogą obejmować dukaty,
    strzały, jedzenie, picie oraz eliksiry poprawiające zdrowie, wytrzymałość
    i witalność.
    """

    liczba_krokow: int
    imie_bohatera: str
    opis_lokalizacji: str
    styl_nagrod: str
    wywolane: bool = False



@dataclass
class ZasadzkaOrkow:
    """
    Opisuje zaplanowaną zasadzkę orków.

    Zasadzka jest losowana na początku wyprawy między 20. a 40. krokiem.
    Po jej uruchomieniu bohater zmienia kierunek na przeciwny do ostatnio
    obranego i przez kilka kroków ucieka bez zwykłej korekcji trasy.
    """

    liczba_krokow: int
    wywolane: bool = False


@dataclass
class SpotkanieMitycznegoPotwora:
    """
    Opisuje zaplanowaną walkę z mitycznym potworem.

    Potwór przenosi bohatera na punkt oddalony od celu o połowę szerokości świata,
    czyli o wartość rozmiar_swiata. Punkt jest wybierany w losowym możliwym kierunku,
    ale zawsze pozostaje w granicach planszy.
    """

    liczba_krokow: int
    imie_potwora: str
    wywolane: bool = False


@dataclass
class SpotkanieElfow:
    """
    Opisuje spotkanie z leśnymi elfami w 101. kroku wyprawy.

    Elfy dają duży bonus, ale narzucają kierunek marszu na 10 kroków.
    """

    liczba_krokow: int = SPOTKANIE_Z_ELFEM
    wywolane: bool = False


@dataclass
class WidokTurtle:
    """
    Przechowuje obiekty turtle potrzebne do rysowania trasy.

    Dzięki osobnej klasie można łatwo przekazywać ekran i pióro między
    funkcjami, a jednocześnie zachować czytelność programu.
    """

    ekran: turtle.Screen
    pisak_sciezek: turtle.Turtle
    pisak_etykiet: turtle.Turtle


# -----------------------------------------------------------------------------
# Funkcje pomocnicze do wejścia użytkownika
# -----------------------------------------------------------------------------


def normalizuj_tekst(text: str) -> str:
    """
    Upraszcza tekst wpisany przez użytkownika.

    Funkcja usuwa spacje z początku i końca, zamienia tekst na małe litery
    i ułatwia porównywanie odpowiedzi takich jak 'Tak', 'TAK' albo ' tak '.
    """
    return text.strip().lower()



def wczytaj_tekst(prompt: str, domyslnie: str) -> str:
    """
    Czyta tekst od użytkownika.

    Jeżeli użytkownik nic nie wpisze, funkcja zwraca wartość domyślną.
    Dzięki temu program bezpiecznie działa także wtedy, gdy ktoś uruchamia go
    po raz pierwszy i nie wie, co wpisać.
    """
    odpowiedz = input(f"{prompt} [domyślnie: {domyslnie}]: ").strip()
    if odpowiedz == "":
        return domyslnie
    return odpowiedz



def wczytaj_liczbe_calkowita(prompt: str, domyslnie: int, minimum: int, maximum: int) -> int:
    """
    Czyta liczbę całkowitą z określonego zakresu.

    Jeśli użytkownik poda błędną wartość, program prosi o poprawkę.
    Po kilku nieudanych próbach przyjmowana jest wartość domyślna.
    """
    for proba in range(3):
        surowy = input(f"{prompt} [{minimum}-{maximum}, domyślnie: {domyslnie}]: ").strip()
        if surowy == "":
            return domyslnie
        try:
            wartosc = int(surowy)
            if minimum <= wartosc <= maximum:
                return wartosc
            print(f"  Wartość musi być w zakresie od {minimum} do {maximum}.")
        except ValueError:
            print("  To nie jest poprawna liczba całkowita.")
        print(f"  Próba {proba + 1}/3. Spróbuj ponownie.")

    print(f"  Przyjmuję bezpieczną wartość domyślną: {domyslnie}.")
    return domyslnie



def wczytaj_limit_krokow(prompt: str, domyslnie: int, minimum: int, maximum: int) -> int:
    """
    Czyta limit kroków albo wybór „aż do skutku”.

    Użytkownik może wpisać zwykłą liczbę kroków, ale może też wpisać:
    - 0,
    - a,
    - az,
    - aż,
    - do skutku,
    - aż do skutku,
    - bez limitu.

    Wtedy funkcja zwraca LIMIT_KROKOW, czyli 0.
    """
    print(
        "Możesz wpisać liczbę kroków albo 'aż do skutku', "
        "jeśli wyprawa ma trwać do sukcesu lub porażki."
    )
    domyslny_tekst = formatuj_limit_krokow(domyslnie)

    zaakceptowany_brak_limitu = {
        "0",
        "a",
        "az",
        "aż",
        "do skutku",
        "az do skutku",
        "aż do skutku",
        "bez limitu",
        "bez limitu krokow",
        "bez limitu kroków",
    }

    for proba in range(3):
        surowy = input(
            f"{prompt} [{minimum}-{maximum}, 0/aż do skutku, domyślnie: {domyslny_tekst}]: "
        ).strip()

        if surowy == "":
            return domyslnie

        znormalizowany = normalizuj_tekst(surowy)
        if znormalizowany in zaakceptowany_brak_limitu:
            return LIMIT_KROKOW

        try:
            wartosc = int(surowy)
            if minimum <= wartosc <= maximum:
                return wartosc
            print(f"  Wartość musi być w zakresie od {minimum} do {maximum} albo wynosić 0.")
        except ValueError:
            print("  To nie jest poprawna liczba ani rozpoznany wybór 'aż do skutku'.")
        print(f"  Próba {proba + 1}/3. Spróbuj ponownie.")

    print(f"  Przyjmuję bezpieczną wartość domyślną: {domyslny_tekst}.")
    return domyslnie


def formatuj_limit_krokow(max_kroki: int) -> str:
    """
    Zwraca czytelny opis limitu kroków.
    """
    if max_kroki == LIMIT_KROKOW:
        return "aż do skutku, bez zwykłego limitu kroków"
    return str(max_kroki)


def wczytaj_liczbe_zmiennoprzecinkowa(prompt: str, domyslnie: float, minimum: float, maximum: float) -> float:
    """
    Czyta liczbę zmiennoprzecinkową z określonego zakresu.

    Funkcja pozwala wpisać np. pozycję startową x, y albo kąt startowy.
    Jeżeli wartość jest błędna, program prosi o poprawę albo przyjmuje domyślną.
    """
    for proba in range(3):
        surowy = input(f"{prompt} [{minimum:g}-{maximum:g}, domyślnie: {domyslnie:g}]: ").strip()
        if surowy == "":
            return domyslnie
        surowy = surowy.replace(",", ".")
        try:
            wartosc = float(surowy)
            if minimum <= wartosc <= maximum:
                return wartosc
            print(f"  Wartość musi być w zakresie od {minimum:g} do {maximum:g}.")
        except ValueError:
            print("  To nie jest poprawna liczba.")
        print(f"  Próba {proba + 1}/3. Spróbuj ponownie.")

    print(f"  Przyjmuję bezpieczną wartość domyślną: {domyslnie:g}.")
    return domyslnie



def wczytaj_wybor(prompt: str, wybory: List[str], domyslnie: str) -> str:
    """
    Czyta wybór użytkownika z listy dozwolonych opcji.

    Użytkownik może wpisać pełną nazwę opcji albo numer z listy.
    Wartość jest normalizowana do małych liter, aby łatwiej ją porównywać.
    """
    print(prompt)
    for indeks, choice in enumerate(wybory, start=1):
        zaznacz = " (domyślnie)" if choice == domyslnie else ""
        print(f"  {indeks}. {choice}{zaznacz}")

    surowy = input("Twój wybór: ").strip()
    if surowy == "":
        return domyslnie

    if surowy.isdigit():
        numer = int(surowy)
        if 1 <= numer <= len(wybory):
            return wybory[numer - 1]

    surowy_znormalizowany = normalizuj_tekst(surowy)
    for choice in wybory:
        if surowy_znormalizowany == normalizuj_tekst(choice):
            return choice

    print(f"  Nie rozpoznano wyboru. Przyjmuję: {domyslnie}.")
    return domyslnie



def wczytaj_tak_nie(prompt: str, domyslnie: bool) -> bool:
    """
    Czyta odpowiedź tak/nie.

    Funkcja akceptuje skróty: t, tak, y, yes oraz n, nie, no.
    """
    domyslny_tekst = "tak" if domyslnie else "nie"
    surowy = input(f"{prompt} [tak/nie, domyślnie: {domyslny_tekst}]: ").strip()
    if surowy == "":
        return domyslnie

    surowy = normalizuj_tekst(surowy)
    if surowy in ("t", "tak", "y", "yes"):
        return True
    if surowy in ("n", "nie", "no"):
        return False

    print(f"  Nie rozpoznano odpowiedzi. Przyjmuję: {domyslny_tekst}.")
    return domyslnie


# -----------------------------------------------------------------------------
# Funkcje matematyczne i geograficzne
# -----------------------------------------------------------------------------


def odleglosc(punkt_a: Tuple[float, float], punkt_b: Tuple[float, float]) -> float:
    """
    Oblicza odległość euklidesową między dwoma punktami.

    W świecie 2D jest to zwykła odległość geometryczna między (x1, y1) i (x2, y2).
    """
    dx = punkt_a[0] - punkt_b[0]
    dy = punkt_a[1] - punkt_b[1]
    return math.hypot(dx, dy)



def normalizuj_kat(kat: float) -> float:
    """
    Sprowadza kąt do zakresu od 0 do 359.999... stopni.

    Dzięki temu kierunek 370 stopni jest traktowany jak 10 stopni.
    """
    return kat % 360



def kat_do_celu(start: Tuple[float, float], cel_docelowy: Tuple[float, float]) -> float:
    """
    Oblicza kąt prowadzący od punktu startowego do celu.

    Wynik jest w stopniach. Kąt 0 oznacza ruch w prawo, 90 oznacza ruch w górę.
    """
    dx = cel_docelowy[0] - start[0]
    dy = cel_docelowy[1] - start[1]
    return normalizuj_kat(math.degrees(math.atan2(dy, dx)))



def obroc_w_strone_celu(konkretny_kat: float, docelowy_kat: float, siła_korekty: float) -> float:
    """
    Delikatnie obraca aktualny kąt w stronę kąta docelowego.

    siła_korekty określa siłę korekty:
    - 0.0 oznacza brak zmiany,
    - 1.0 oznacza natychmiastowe ustawienie kąta docelowego.

    Dzięki tej funkcji ruch automatyczny nie wygląda jak teleportacja wprost do celu.
    """
    roznica = (docelowy_kat - konkretny_kat + 180) % 360 - 180
    return normalizuj_kat(konkretny_kat + roznica * siła_korekty)



def limit_bledu_nawigacji(bohater: Bohater, ustawienia: UstawieniaWyprawy) -> int:
    """
    Wyznacza maksymalny błąd nawigacji w stopniach.

    Błąd zależy od stanu bohatera. Im słabsze zdrowie, wytrzymałość i witalność,
    tym większe ryzyko pomyłki przy zwykłej korekcie drogi. Wyjątek: gdy bohater
    jest już blisko celu, czyli w odległości 30 jednostek lub mniejszej, maksymalny
    błąd wynosi tylko 1 stopień niezależnie od parametrów.

    Zasady podstawowe poza strefą 30 jednostek od celu:
    - wszystkie parametry 80-100: maksymalny błąd ±3°,
    - co najmniej jeden parametr 60-79: maksymalny błąd losowany z zakresu ±5° do ±20°,
    - wszystkie parametry poniżej 60: maksymalny błąd ±30°.

    Przypadki mieszane, w których jakiś parametr spada poniżej 60, ale nie wszystkie
    są poniżej 60, są traktowane ostrożnie: program losuje duży błąd z zakresu
    ±20° do ±30°.
    """
    cel = (ustawienia.cel_x, ustawienia.cel_y)
    if odleglosc(bohater.pozycja(), cel) <= 30.0:
        return 1

    wartosci = [bohater.zasoby.zdrowie, bohater.zasoby.wytrzymalosc, bohater.zasoby.witalnosc]

    if all(wartosc >= 80 for wartosc in wartosci):
        return 3
    if all(wartosc < 60 for wartosc in wartosci):
        return 30
    if any(60 <= wartosc < 80 for wartosc in wartosci):
        return random.randint(5, 20)
    if any(wartosc < 60 for wartosc in wartosci):
        return random.randint(20, 30)
    return 3


def opis_bledu_nawigacji(limit_spadku: int) -> str:
    """
    Wyjaśnia w terminalu, z czego wynika zakres błędu nawigacji.
    """
    if limit_spadku == 1:
        return "bohater jest bardzo blisko celu"
    if limit_spadku == 3:
        return "bardzo dobre parametry życiowe"
    if limit_spadku == 30:
        return "wszystkie parametry życiowe są poniżej 60"
    if limit_spadku >= 20:
        return "co najmniej jeden parametr jest bardzo osłabiony"
    return "co najmniej jeden parametr mieści się w zakresie 60-79"


def wybierz_niespotkane_imie(
    bohater: Bohater,
    preferowane_imiona: List[str],
    zezwol_na_globalne_rozwiazanie_awaryjne: bool = True,
) -> Optional[str]:
    """
    Wybiera imię bohatera, którego Zwiadowca jeszcze nie spotkał.

    Parametry:
    - bohater: aktualny bohater wyprawy; w jego polu zapamietaj_imona_bohaterow zapisywana
      jest historia spotkanych postaci,
    - preferowane_imiona: lista imion najlepiej pasujących do danej sytuacji,
    - zezwol_na_globalne_rozwiazanie_awaryjne: gdy True, po wyczerpaniu preferowane_imiona program
      dobiera imię z szerszej puli około dziesięciu bohaterów.

    Funkcja zwraca wybrane imię albo None, jeżeli nie ma już dostępnego
    niepowtórzonego imienia w dozwolonej puli.
    """
    imiona: List[str] = []
    for nazwa in preferowane_imiona:
        if nazwa not in imiona:
            imiona.append(nazwa)

    if zezwol_na_globalne_rozwiazanie_awaryjne:
        for nazwa in PULA_IMION_POZYTYWNYCH_BOHATEROW:
            if nazwa not in imiona:
                imiona.append(nazwa)

    dostepne = [nazwa for nazwa in imiona if nazwa not in bohater.zapamietaj_imona_bohaterow]
    if not dostepne:
        return None

    wybrane_imie = random.choice(dostepne)
    bohater.zapamietaj_imona_bohaterow.add(wybrane_imie)
    return wybrane_imie


def wybierz_pozytywne_spotkanie_dla_bohatera(
    bohater: Bohater,
    ustawienia: UstawieniaWyprawy,
    spotkanie: PozytywneSpotkanie,
) -> Tuple[str, str, str]:
    """
    Dobiera pozytywne spotkanie tak, aby nie powtarzać imion bohaterów.

    Parametry:
    - bohater: aktualny bohater, który pamięta już spotkane imiona,
    - ustawienia: ustawienia wyprawy; określają misję i teren,
    - spotkanie: zaplanowane spotkanie wylosowane na początku wyprawy.

    Funkcja próbuje najpierw użyć zaplanowanego bohatera. Jeżeli to imię
    pojawiło się wcześniej, wybiera inną opcję pasującą do misji i terenu.
    """
    opcje = opcje_pozytywnych_postaci(ustawienia)

    if spotkanie.imie_bohatera not in bohater.zapamietaj_imona_bohaterow:
        bohater.zapamietaj_imona_bohaterow.add(spotkanie.imie_bohatera)
        return spotkanie.imie_bohatera, spotkanie.opis_lokalizacji, spotkanie.styl_nagrod

    nieuzyte_opcje = [option for option in opcje if option[0] not in bohater.zapamietaj_imona_bohaterow]
    if nieuzyte_opcje:
        imie_bohatera, opis_lokalizacji, styl_nagrod = random.choice(nieuzyte_opcje)
        bohater.zapamietaj_imona_bohaterow.add(imie_bohatera)
        return imie_bohatera, opis_lokalizacji, styl_nagrod

    imie_awaryjne = wybierz_niespotkane_imie(bohater, PULA_IMION_POZYTYWNYCH_BOHATEROW, zezwol_na_globalne_rozwiazanie_awaryjne=False)
    if imie_awaryjne is not None:
        return imie_awaryjne, "nieoczekiwany punkt pomocy na szlaku", "eliksiry"

    # Bardzo długa wyprawa może wyczerpać całą pulę imion. Wtedy zachowujemy
    # zaplanowane spotkanie, ale taka sytuacja powinna być rzadka.
    return spotkanie.imie_bohatera, spotkanie.opis_lokalizacji, spotkanie.styl_nagrod


def przesun_punkt(x: float, y: float, kat: float, dystans_do_przebycia: float) -> Tuple[float, float]:
    """
    Zwraca nowe współrzędne po ruchu pod danym kątem.

    Funkcja nie zmienia obiektu Bohater bezpośrednio. Tylko oblicza, gdzie obiekt
    znalazłby się po wykonaniu ruchu.
    """
    radians = math.radians(kat)
    nowy_x = x + math.cos(radians) * dystans_do_przebycia
    nowy_y = y + math.sin(radians) * dystans_do_przebycia
    return nowy_x, nowy_y



def ogranicz_do_granic_swiata(wartosc: float, rozmiar_swiata: int) -> float:
    """
    Ogranicza jedną współrzędną do granic świata.
    """
    return max(-rozmiar_swiata, min(rozmiar_swiata, wartosc))


def limit_jedzenia_i_wody(bohater: Bohater) -> int:
    """
    Zwraca limit przenoszenia jedzenia i picia.

    Bez konia bohater może rozsądnie nieść po 50 porcji. Po zdobyciu konia
    juki zwiększają limit do 100 porcji jedzenia i 100 porcji picia.
    """
    if bohater.kon is not None:
        return KON_POJEMNOSC_WODY_I_JEDZENIA
    return PODSTAWOWA_POJEMNOSC_WODY_I_JEDZENIA


def wymus_limit_przechowywania(bohater: Bohater) -> List[str]:
    """
    Pilnuje limitu przenoszenia jedzenia i picia.

    Funkcja zwraca komunikaty tylko wtedy, gdy zapasy przekroczyły pojemność
    plecaka albo juków konia. Dzięki temu użytkownik widzi, dlaczego część
    nadmiarowych zapasów nie została zabrana dalej.
    """
    wiadomosci: List[str] = []
    pojemnosc = limit_jedzenia_i_wody(bohater)

    if bohater.zasoby.jedzenie > pojemnosc:
        nadmiar = bohater.zasoby.jedzenie - pojemnosc
        bohater.zasoby.jedzenie = pojemnosc
        wiadomosci.append(
            f"Limit przenoszenia jedzenia wynosi {pojemnosc}. "
            f"Nadmiarowe jedzenie pozostawiono na szlaku: -{nadmiar}."
        )

    if bohater.zasoby.woda > pojemnosc:
        nadmiar = bohater.zasoby.woda - pojemnosc
        bohater.zasoby.woda = pojemnosc
        wiadomosci.append(
            f"Limit przenoszenia picia wynosi {pojemnosc}. "
            f"Nadmiarowe picie pozostawiono na szlaku: -{nadmiar}."
        )

    return wiadomosci


# -----------------------------------------------------------------------------
# Funkcje konfigurujące wyprawę
# -----------------------------------------------------------------------------


def wyswietl_wprowadzenie() -> None:
    """
    Wyświetla wprowadzenie fabularne i opis zasad programu.
    """
    print("\n" + "=" * 78)
    print("SYMULATOR WYPRAWY ZWIADOWCY PO DWUWYMIAROWYM ŚWIECIE")
    print("=" * 78)
    print(
        "Jesteś Zwiadowcą w świecie inspirowanym opowieściami Tolkiena.\n"
        "Twoim zadaniem jest przejść przez niebezpieczne krainy, pilnować zasobów,\n"
        "reagować na pogodę, spotkania i zdarzenia losowe, a na końcu dotrzeć\n"
        "do celu albo przetrwać jak najdłużej.\n"
    )
    print("Co oznaczają parametry postaci?")
    print("  - jedzenie: zapasy żywności zużywane w kolejnych krokach")
    print("  - picie: zapasy wody, szczególnie ważne dla zdrowia i witalności")
    print("  - strzały: służą do polowania i obrony przed groźnymi zwierzętami")
    print("  - dukaty: waluta używana w chatach kupców i gospodach")
    print("  - zdrowie: ogólny stan bohatera")
    print("  - wytrzymałość: wpływa na marsz i zmęczenie")
    print("  - witalność: wpływa na prędkość i odporność na trudne zdarzenia")
    print("  - eliksiry: osobne zapasy ratunkowe używane automatycznie, gdy dany parametr spadnie krytycznie nisko")
    print()
    drukuj_zasady_punktacji()
    print("=" * 78 + "\n")



def przydziel_poczatkowe_zasoby(suma_punktow: int) -> Zasoby:
    """
    Pozwala użytkownikowi rozdzielić punkty między jedzenie, picie i strzały.

    Niewykorzystane punkty są zamieniane na dodatkowe dukaty, aby użytkownik
    nie został ukarany za ostrożne planowanie.
    """
    print("\nROZDZIELANIE ZASOBÓW")
    print(f"Masz {suma_punktow} punktów do rozdzielenia na jedzenie, picie i strzały.")
    print("Każdy punkt daje 1 jednostkę wybranego zasobu.")
    print("Niewykorzystane punkty zostaną zamienione na dukaty: 1 punkt = 2 dukaty.")

    domyslne_jedzenie = 14
    domyslna_woda = 14
    domyslne_strzaly = 7

    for _ in range(3):
        jedzenie = wczytaj_liczbe_calkowita("Ile punktów przeznaczasz na jedzenie?", domyslne_jedzenie, 0, suma_punktow)
        woda = wczytaj_liczbe_calkowita("Ile punktów przeznaczasz na picie?", domyslna_woda, 0, suma_punktow)
        strzaly = wczytaj_liczbe_calkowita("Ile punktów przeznaczasz na strzały?", domyslne_strzaly, 0, suma_punktow)
        wydane = jedzenie + woda + strzaly

        if wydane <= suma_punktow:
            pozostalo = suma_punktow - wydane
            dukaty = DOMYSLNA_ILOSC_DUKATOW_NA_POCZATKU + pozostalo * 2
            print(
                f"Przyjęto zasoby: jedzenie={jedzenie}, picie={woda}, strzały={strzaly}, "
                f"dukaty={dukaty}."
            )
            return Zasoby(jedzenie=jedzenie, woda=woda, strzaly=strzaly, dukaty=dukaty)

        print(
            f"Suma punktów wynosi {wydane}, a dostępne jest tylko {suma_punktow}. "
            "Spróbuj ponownie."
        )

    print("Za dużo błędnych prób. Przyjmuję domyślny podział zasobów.")
    return Zasoby(
        jedzenie=domyslne_jedzenie,
        woda=domyslna_woda,
        strzaly=domyslne_strzaly,
        dukaty=DOMYSLNA_ILOSC_DUKATOW_NA_POCZATKU,
    )



def wybierz_cel(typ_misji: str, rozmiar_swiata: int) -> Tuple[float, float]:
    """
    Ustala punkt docelowy wyprawy.

    Dla gotowych misji cel jest ustawiany automatycznie. Dla misji 'wlasny cel'
    użytkownik może sam podać współrzędne celu w granicach świata.
    """
    if typ_misji == "wlasny cel":
        print("\nWybierz współrzędne celu wyprawy.")
        cel_x = wczytaj_liczbe_zmiennoprzecinkowa("Współrzędna X celu", rozmiar_swiata * 0.7, -rozmiar_swiata, rozmiar_swiata)
        cel_y = wczytaj_liczbe_zmiennoprzecinkowa("Współrzędna Y celu", rozmiar_swiata * 0.7, -rozmiar_swiata, rozmiar_swiata)
        return cel_x, cel_y

    z_gory_okreslone_cele = {
        "poselstwo do rivendell": (rozmiar_swiata * 0.78, rozmiar_swiata * 0.70),
        "zwiad w morii": (-rozmiar_swiata * 0.72, rozmiar_swiata * 0.62),
        "ziola dla gondoru": (rozmiar_swiata * 0.66, -rozmiar_swiata * 0.72),
        "tropienie golluma": (-rozmiar_swiata * 0.62, -rozmiar_swiata * 0.70),
    }
    return z_gory_okreslone_cele[typ_misji]



def wczytaj_parametry_poczatkowe() -> Tuple[UstawieniaWyprawy, Bohater]:
    """
    Pobiera od użytkownika wszystkie początkowe parametry wyprawy.

    Funkcja tworzy dwa obiekty:
    - UstawieniaWyprawy z ustawieniami świata i misji,
    - Bohater ze stanem bohatera.
    """
    nazwa_ekspedycji = wczytaj_tekst("Podaj nazwę wyprawy", "Szlak do Rivendell")
    imie_bohatera = wczytaj_tekst("Podaj imię bohatera", "Aradan")

    trudnosc = wczytaj_wybor(
        "Wybierz poziom trudności:",
        ["latwy", "normalny", "trudny"],
        "normalny",
    )

    typ_terenu = wczytaj_wybor(
        "Wybierz dominujący rodzaj terenu:",
        ["rowniny rohanu", "lasy mirkwood", "gory mgliste", "martwe bagna"],
        "lasy mirkwood",
    )

    typ_misji = wczytaj_wybor(
        "Wybierz rodzaj misji:",
        list(CELE_MISJI.keys()),
        "poselstwo do rivendell",
    )
    print(f"Opis misji: {CELE_MISJI[typ_misji]}")

    rozmiar_swiata = wczytaj_liczbe_calkowita("Podaj rozmiar świata", 100, 40, 250)
    start_x = wczytaj_liczbe_zmiennoprzecinkowa("Podaj startową współrzędną X", 0.0, -rozmiar_swiata, rozmiar_swiata)
    start_y = wczytaj_liczbe_zmiennoprzecinkowa("Podaj startową współrzędną Y", 0.0, -rozmiar_swiata, rozmiar_swiata)
    start_kat = wczytaj_liczbe_zmiennoprzecinkowa("Podaj kąt startowy w stopniach", 45.0, 0.0, 359.0)
    start_kat = normalizuj_kat(start_kat)

    cel_x, cel_y = wybierz_cel(typ_misji, rozmiar_swiata)

    sugerowane_kroki = int((int(rozmiar_swiata / 3) + 18) * USTAWIENIA_TRUDNOSCI[trudnosc]["wspolczynnik_krokow"])
    print(
        f"Sugerowany zwykły limit dla tej mapy i trudności wynosi około {sugerowane_kroki} kroków, "
        "ale domyślnie program wybiera tryb 'aż do skutku'."
    )
    max_kroki = wczytaj_limit_krokow("Podaj maksymalną liczbę kroków", LIMIT_KROKOW, 10, 500)

    tryb_sterowania = wczytaj_wybor(
        "Wybierz tryb ruchu:",
        ["automatyczny", "manualny"],
        "automatyczny",
    )

    uzyj_turtle = wczytaj_tak_nie("Czy narysować trasę w oknie turtle?", True)

    zasoby = przydziel_poczatkowe_zasoby(DOMYSLNE_PUNKTY_PRZYDZIALU)
    bohater = Bohater(
        nazwa=imie_bohatera,
        x=start_x,
        y=start_y,
        kat=start_kat,
        zasoby=zasoby,
    )

    ustawienia = UstawieniaWyprawy(
        nazwa_ekspedycji=nazwa_ekspedycji,
        typ_misji=typ_misji,
        typ_terenu=typ_terenu,
        trudnosc=trudnosc,
        rozmiar_swiata=rozmiar_swiata,
        max_kroki=max_kroki,
        cel_x=cel_x,
        cel_y=cel_y,
        tryb_sterowania=tryb_sterowania,
        uzyj_turtle=uzyj_turtle,
    )

    return ustawienia, bohater



def wyswietl_podsumowanie_startu(ustawienia: UstawieniaWyprawy, bohater: Bohater) -> None:
    """
    Wyświetla pełne podsumowanie wyprawy przed pierwszym krokiem.
    """
    print("\n" + "-" * 78)
    print("POCZĄTEK WYPRAWY")
    print("-" * 78)
    print(f"Nazwa wyprawy: {ustawienia.nazwa_ekspedycji}")
    print(f"Bohater: {bohater.nazwa}")
    print(f"Misja: {ustawienia.typ_misji} - {CELE_MISJI[ustawienia.typ_misji]}")
    print(f"Teren: {ustawienia.typ_terenu}")
    print(f"Poziom trudności: {ustawienia.trudnosc}")
    print(f"Pozycja startowa: {bohater.pozycja_tekst()}")
    print(f"Kąt startowy: {bohater.kat:.1f} stopni")
    print(f"Cel wyprawy: ({ustawienia.cel_x:.1f}, {ustawienia.cel_y:.1f})")
    print(
        "Granice świata: "
        f"x od {-ustawienia.rozmiar_swiata} do {ustawienia.rozmiar_swiata}, "
        f"y od {-ustawienia.rozmiar_swiata} do {ustawienia.rozmiar_swiata}"
    )
    print(f"Warunek sukcesu: odległość od celu < {ODLEGLOSC_DO_CELU:g}; po spełnieniu warunku pozycja jest ustawiana dokładnie na celu")
    print(f"Korekcja automatycznego kierunku: co {ODSTEP_MIEDZY_KOREKTAMI_POLOZENIA} kroków, z błędem zależnym od parametrów życiowych")
    print(f"Lokacje poboczne: jeśli bohater znajdzie się bliżej niż {ZASIEG_WYKRYWANIA_LOKALIZACJI:g} jednostek od nieodwiedzonej lokacji, najpierw idzie do niej; dojście oznacza dystans ≤ {ZASIEG_DOTARCIA_DO_LOKALIZACJI:g}")
    print(f"Limit kroków: {formatuj_limit_krokow(ustawienia.max_kroki)}")
    print(f"Tryb ruchu: {ustawienia.tryb_sterowania}")
    print(f"Początkowe zasoby: {formatowanie_zasobow(bohater.zasoby.kopia())}")
    print(f"Limit przenoszenia jedzenia i picia na starcie: {limit_jedzenia_i_wody(bohater)} / {limit_jedzenia_i_wody(bohater)}")
    print("-" * 78 + "\n")


# -----------------------------------------------------------------------------
# Tworzenie świata
# -----------------------------------------------------------------------------


def stworz_swiat(ustawienia: UstawieniaWyprawy) -> List[ElementSwiata]:
    """
    Tworzy listę ważnych elementów świata.

    Elementy są rozmieszczone skalowalnie względem rozmiaru świata.
    Dzięki temu program działa zarówno dla małej, jak i dużej mapy.
    """
    s = ustawienia.rozmiar_swiata
    elementy = [
        ElementSwiata("Chata Beorna", "kupiec", -0.55 * s, 0.40 * s, 9.0),
        ElementSwiata("Gospoda Pod Rozbrykanym Kucykiem", "kupiec", 0.20 * s, -0.58 * s, 9.0),
        ElementSwiata("Źródło Nimrodel", "odpoczynek", -0.15 * s, 0.55 * s, 8.0),
        ElementSwiata("Polana dzikich koni", "kon", 0.45 * s, 0.10 * s, 10.0),
        ElementSwiata("Martwe Bagno", "niebezpieczenstwo", -0.25 * s, -0.30 * s, 10.0),
        ElementSwiata("Jagodowy zagajnik", "jedzenie", 0.52 * s, -0.22 * s, 8.0),
        ElementSwiata("Ruiny starej strażnicy", "skarb", -0.68 * s, -0.05 * s, 8.0),
        ElementSwiata("Stary trakt kupców", "skrot", 0.00 * s, 0.20 * s, 8.0),
        ElementSwiata("Cel misji", "cel", ustawienia.cel_x, ustawienia.cel_y, ODLEGLOSC_DO_CELU),
    ]
    return elementy


# -----------------------------------------------------------------------------
# Funkcje dotyczące ruchu i zużycia zasobów
# -----------------------------------------------------------------------------


def aktualna_predkosc(bohater: Bohater, ustawienia: UstawieniaWyprawy, pogoda: str) -> float:
    """
    Oblicza prędkość bohatera w aktualnym kroku.

    Prędkość zależy od:
    - wytrzymałości,
    - witalności,
    - terenu,
    - pogody,
    - ewentualnej premii od konia.
    """
    czesc_dotyczaca_wytrzymalosci = bohater.zasoby.wytrzymalosc / 28.0
    czesc_dotyczaca_witalnosci = bohater.zasoby.witalnosc / 42.0
    predkosc_bazowa = 4.0 + czesc_dotyczaca_wytrzymalosci + czesc_dotyczaca_witalnosci

    wspolczynnik_terenu = USTAWIENIA_TERENU[ustawienia.typ_terenu]["speed"]
    wspolczynnik_pogody = USTAWIENIA_POGODY[pogoda]["speed"]

    wspolczynnik_konia = 1.0
    if bohater.kon is not None and bohater.kon.jest_zdrowy():
        wspolczynnik_konia += bohater.kon.predkosc_bonusowa

    speed = predkosc_bazowa * wspolczynnik_terenu * wspolczynnik_pogody * wspolczynnik_konia
    return max(1.2, speed)



def zuzyj_zasoby(bohater: Bohater, ustawienia: UstawieniaWyprawy, pogoda: str) -> List[str]:
    """
    Zużywa zasoby po wykonaniu kroku.

    Funkcja zwraca listę opisów zmian, aby można je było wypisać w terminalu.
    """
    wiadomosci: List[str] = []
    wspolczynnik_trudnosci = USTAWIENIA_TRUDNOSCI[ustawienia.trudnosc]["konsumpcja"]
    wspolczynnik_terenu = USTAWIENIA_TERENU[ustawienia.typ_terenu]["koszt_wytrzymalosci"]
    pogoda_info = USTAWIENIA_POGODY[pogoda]

    strata_jedzenia = max(1, round(1 * wspolczynnik_trudnosci))
    strata_wody = max(1, round(1 * wspolczynnik_trudnosci * pogoda_info["koszt_wody"]))
    strata_wytrzymalosci = max(1, round(3 * wspolczynnik_trudnosci * wspolczynnik_terenu * pogoda_info["koszt_wytrzymalosci"]))
    strata_witalnosci = max(0, round(1 * wspolczynnik_trudnosci * pogoda_info["koszt_wytrzymalosci"]))

    bohater.zasoby.jedzenie -= strata_jedzenia
    bohater.zasoby.woda -= strata_wody
    bohater.zasoby.wytrzymalosc -= strata_wytrzymalosci
    bohater.zasoby.witalnosc -= strata_witalnosci

    wiadomosci.append(
        f"Marsz kosztował: jedzenie -{strata_jedzenia}, picie -{strata_wody}, "
        f"wytrzymałość -{strata_wytrzymalosci}, witalność -{strata_witalnosci}."
    )

    if bohater.zasoby.jedzenie <= 0:
        bohater.zasoby.zdrowie -= 6
        bohater.zasoby.wytrzymalosc -= 4
        wiadomosci.append("Brak jedzenia osłabił bohatera: zdrowie -6, wytrzymałość -4.")

    if bohater.zasoby.woda <= 0:
        bohater.zasoby.zdrowie -= 8
        bohater.zasoby.witalnosc -= 6
        wiadomosci.append("Brak picia jest groźny: zdrowie -8, witalność -6.")

    if bohater.kon is not None:
        wiadomosc_kon = opiekuj_sie_koniem(bohater)
        wiadomosci.extend(wiadomosc_kon)

    bohater.zasoby.zacisk()
    return wiadomosci



def opiekuj_sie_koniem(bohater: Bohater) -> List[str]:
    """
    Aktualizuje stan konia po kroku wyprawy.

    Koń zużywa siły w marszu. Jeżeli bohater ma zapasy, część zasobów jest
    przeznaczana na utrzymanie konia. Gdy brakuje zasobów, koń traci zdrowie.
    """
    wiadomosci: List[str] = []
    if bohater.kon is None:
        return wiadomosci

    bohater.kon.wytrzymalosc -= 3

    if bohater.zasoby.jedzenie > 0 and bohater.zasoby.woda > 0:
        # Koń nie zużywa dodatkowych zasobów w każdym kroku bardzo agresywnie,
        # ale co pewien czas potrzebuje paszy i wody. Losowość imituje warunki marszu.
        if random.random() < 0.35:
            bohater.zasoby.jedzenie -= 1
            bohater.zasoby.woda -= 1
            bohater.kon.wytrzymalosc += 2
            wiadomosci.append("Koń otrzymał paszę i wodę: jedzenie -1, picie -1, wytrzymałość konia +2.")
    else:
        bohater.kon.zdrowie -= 5
        bohater.kon.wytrzymalosc -= 3
        wiadomosci.append("Brak zapasów dla konia: zdrowie konia -5, wytrzymałość konia -3.")

    bohater.kon.zacisk()

    if not bohater.kon.jest_zdrowy():
        wiadomosci.append("Koń jest zbyt wyczerpany, aby dalej pomagać w marszu.")

    return wiadomosci



def wymus_granice_swiata(bohater: Bohater, ustawienia: UstawieniaWyprawy) -> List[str]:
    """
    Obsługuje próbę wyjścia poza granice świata.

    Bohater zostaje cofnięty do najbliższej granicy, traci trochę sił i odwraca
    kierunek ruchu. Dzięki temu symulacja nie wychodzi poza planszę.
    """
    wiadomosci: List[str] = []
    stary_x, stary_y = bohater.x, bohater.y
    bohater.x = ogranicz_do_granic_swiata(bohater.x, ustawienia.rozmiar_swiata)
    bohater.y = ogranicz_do_granic_swiata(bohater.y, ustawienia.rozmiar_swiata)

    if bohater.x != stary_x or bohater.y != stary_y:
        bohater.zasoby.wytrzymalosc -= 5
        bohater.zasoby.zdrowie -= 2
        bohater.kat = normalizuj_kat(bohater.kat + 180)
        bohater.zasoby.zacisk()
        wiadomosci.append(
            "Bohater dotarł do granicy świata. Pozycja została ograniczona, "
            "kierunek odwrócony, zdrowie -2, wytrzymałość -5."
        )

    return wiadomosci


# -----------------------------------------------------------------------------
# Decyzje i akcje bohatera
# -----------------------------------------------------------------------------


def wybierz_akcje_automatyczna(bohater: Bohater) -> str:
    """
    Wybiera akcję w trybie automatycznym.

    Program podejmuje prostą decyzję:
    - przy niskim jedzeniu i dostępnych strzałach próbuje polować,
    - przy niskim piciu szuka wody,
    - przy dużym zmęczeniu odpoczywa,
    - w przeciwnym razie maszeruje do celu.
    """
    if bohater.zasoby.jedzenie <= 4 and bohater.zasoby.strzaly > 0:
        return "polowanie"
    if bohater.zasoby.woda <= 4:
        return "szukanie wody i roślin"
    if bohater.zasoby.wytrzymalosc <= 25 or bohater.zasoby.witalnosc <= 20:
        return "odpoczynek"
    return "marsz"



def wybierz_akcje_reczna(bohater: Bohater) -> str:
    """
    Pyta użytkownika, co bohater ma zrobić w bieżącym kroku.

    Tryb manualny jest nadal prosty, ale pozwala sterować przebiegiem wyprawy.
    """
    print("\nWybierz akcję bohatera:")
    print("  1. marsz - idź dalej")
    print("  2. zmiana kierunku - ustaw nowy kąt i idź dalej")
    print("  3. polowanie - zużyj strzałę, aby zdobyć jedzenie")
    print("  4. szukanie wody i roślin - szansa na zapasy")
    print("  5. odpoczynek - odzyskaj siły kosztem czasu i zasobów")

    surowy = input("Twój wybór [domyślnie: 1]: ").strip()
    if surowy == "":
        return "marsz"
    if surowy == "1":
        return "marsz"
    if surowy == "2":
        nowy_kat = wczytaj_liczbe_zmiennoprzecinkowa("Podaj nowy kąt ruchu", bohater.kat, 0.0, 359.0)
        bohater.kat = normalizuj_kat(nowy_kat)
        return "zmiana kierunku"
    if surowy == "3":
        return "polowanie"
    if surowy == "4":
        return "szukanie wody i roślin"
    if surowy == "5":
        return "odpoczynek"

    print("Nie rozpoznano akcji. Bohater wykona zwykły marsz.")
    return "marsz"



def wykonaj_akcje(
    akcja: str,
    bohater: Bohater,
    ustawienia: UstawieniaWyprawy,
    pogoda: str,
    liczba_krokow: int,
    elementy: List[ElementSwiata],
) -> List[str]:
    """
    Wykonuje wybraną akcję bohatera.

    Funkcja zmienia położenie albo zasoby i zwraca listę opisów, które później
    zostaną pokazane w terminalu.
    """
    wiadomosci: List[str] = []

    if akcja in ("marsz", "zmiana kierunku"):
        wiadomosci.extend(wykonaj_marsz(bohater, ustawienia, pogoda, liczba_krokow, elementy))
    elif akcja == "polowanie":
        wiadomosci.extend(wykonaj_polowanie(bohater, ustawienia))
    elif akcja == "szukanie wody i roślin":
        wiadomosci.extend(wykonaj_przeszukiwanie(bohater))
    elif akcja == "odpoczynek":
        wiadomosci.extend(wykonaj_odpoczynek(bohater))
    else:
        wiadomosci.append("Nieznana akcja. Bohater traci chwilę na naradę z samym sobą.")
        bohater.zasoby.wytrzymalosc -= 1
        bohater.zasoby.zacisk()

    return wiadomosci



def znajdz_element_swiata_po_nazwie(elementy: List[ElementSwiata], nazwa: str) -> Optional[ElementSwiata]:
    """
    Wyszukuje element świata po nazwie.

    Funkcja jest używana przez mechanizm tymczasowego celu lokacji. Jeśli bohater
    już wcześniej wybrał lokację, program musi odnaleźć jej współrzędne w kolejnych
    krokach wyprawy.
    """
    for element in elementy:
        if element.nazwa == nazwa:
            return element
    return None


def czy_kandydat_na_lokacje(element: ElementSwiata) -> bool:
    """
    Sprawdza, czy element świata może być tymczasową lokacją do odwiedzenia.

    Główny cel misji nie jest traktowany jako zwykła lokacja poboczna, ponieważ
    ma własny warunek sukcesu. Odwiedzone miejsca również nie są wybierane drugi raz.
    """
    return element.rodzaj != "cel" and not element.odwiedzone


def wybierz_cel_nawigacji(
    bohater: Bohater,
    ustawienia: UstawieniaWyprawy,
    elementy: List[ElementSwiata],
) -> Tuple[str, Tuple[float, float], List[str]]:
    """
    Wybiera aktualny cel nawigacji dla trybu automatycznego.

    Zasada jest następująca:
    1. jeśli bohater ma już wybraną pobliską lokację i jeszcze jej nie odwiedził,
       nadal idzie najpierw do niej;
    2. jeśli nie ma lokacji aktywnej, a w odległości poniżej 40 jednostek znajduje
       się nieodwiedzona lokacja, program wybiera najbliższą taką lokację;
    3. w pozostałych przypadkach bohater idzie do głównego celu wyprawy.
    """
    wiadomosci: List[str] = []

    if bohater.nazwa_celu_lokalizacji is not None:
        aktywny = znajdz_element_swiata_po_nazwie(elementy, bohater.nazwa_celu_lokalizacji)
        if aktywny is not None and czy_kandydat_na_lokacje(aktywny):
            wiadomosci.append(
                f"Nawigacja: bohater nadal traktuje lokację '{aktywny.nazwa}' jako tymczasowy cel. "
                "Dopiero po jej osiągnięciu wróci do marszu na główny cel."
            )
            return aktywny.nazwa, aktywny.pozycja(), wiadomosci
        bohater.nazwa_celu_lokalizacji = None

    bliskie_lokalizacje = [
        element
        for element in elementy
        if czy_kandydat_na_lokacje(element)
        and odleglosc(bohater.pozycja(), element.pozycja()) < ZASIEG_WYKRYWANIA_LOKALIZACJI
    ]

    if bliskie_lokalizacje:
        wybrane = min(bliskie_lokalizacje, key=lambda element: odleglosc(bohater.pozycja(), element.pozycja()))
        bohater.nazwa_celu_lokalizacji = wybrane.nazwa
        wiadomosci.append(
            f"Nawigacja: wykryto pobliską lokację '{wybrane.nazwa}' "
            f"w odległości {odleglosc(bohater.pozycja(), wybrane.pozycja()):.2f}. "
            "Bohater najpierw pójdzie w jej kierunku, a potem wróci do głównego celu."
        )
        return wybrane.nazwa, wybrane.pozycja(), wiadomosci

    cel = (ustawienia.cel_x, ustawienia.cel_y)
    return "główny cel wyprawy", cel, wiadomosci


def wykonaj_wymuszony_marsz(
    bohater: Bohater,
    ustawienia: UstawieniaWyprawy,
    pogoda: str,
) -> List[str]:
    """
    Wykonuje jeden krok marszu w kierunku wymuszonym przez zdarzenie.

    Parametry:
    - bohater: bohater, którego pozycja i zasoby zostaną zmienione,
    - ustawienia: ustawienia świata i trudności,
    - pogoda: aktualna pogoda wpływająca na prędkość i koszt ruchu.

    Funkcja nie wykonuje zwykłej korekcji nawigacji, nie wybiera lokacji pobocznej
    i nie pyta użytkownika o akcję. Bohater porusza się pod aktualnym kątem, bo
    kierunek narzuciły orki albo leśne elfy.
    """
    wiadomosci: List[str] = []

    if bohater.wymuszone_kierunki_pozostale_kroki <= 0:
        return wiadomosci

    powod = bohater.powod_wymuszonego_kierunku or "wymuszony kierunek"
    pozostale_przed = bohater.wymuszone_kierunki_pozostale_kroki
    stara_pozycja = bohater.pozycja()
    speed = aktualna_predkosc(bohater, ustawienia, pogoda)

    bohater.x, bohater.y = przesun_punkt(bohater.x, bohater.y, bohater.kat, speed)
    bohater.wymuszone_kierunki_pozostale_kroki -= 1

    wiadomosci.append(
        f"Marsz wymuszony ({powod}): bohater nie może teraz korygować trasy. "
        f"Idzie pod kątem {bohater.kat:.1f} stopni. "
        f"To krok {pozostale_przed} z pozostałego wymuszonego odcinka."
    )
    wiadomosci.append(
        f"Prędkość w tym kroku: {speed:.2f}. "
        f"Ruch z ({stara_pozycja[0]:.1f}, {stara_pozycja[1]:.1f}) do {bohater.pozycja_tekst()}."
    )

    wiadomosci.extend(zuzyj_zasoby(bohater, ustawienia, pogoda))
    wiadomosci.extend(wymus_granice_swiata(bohater, ustawienia))

    if bohater.wymuszone_kierunki_pozostale_kroki <= 0:
        wiadomosci.append(
            f"Koniec wymuszonego kierunku ({powod}). Od następnego zwykłego marszu "
            "bohater może znowu korzystać z normalnej nawigacji."
        )
        bohater.wymuszone_kierunki_pozostale_kroki = 0
        bohater.powod_wymuszonego_kierunku = ""

    return wiadomosci


def wykonaj_marsz(
    bohater: Bohater,
    ustawienia: UstawieniaWyprawy,
    pogoda: str,
    liczba_krokow: int,
    elementy: List[ElementSwiata],
) -> List[str]:
    """
    Przesuwa bohatera w świecie.

    W trybie automatycznym bohater nie poprawia kierunku co krok. Zwykła korekcja
    kąta następuje tylko co piąty krok. Wtedy program wybiera najpierw pobliską
    lokację, jeśli taka jest dostępna, albo główny cel wyprawy. Do wybranego kąta
    dodawany jest błąd zależny od parametrów życiowych. Zdarzenia specjalne, które
    wprost podają dokładny kierunek, nadal ustawiają kąt idealnie poza tą zasadą.

    Dodatkowa zasada końcówki trasy: jeśli bohater jest w odległości 20 jednostek
    od głównego celu i aktualnie idzie właśnie do celu, długość ruchu nie może być
    większa niż pozostała odległość. Dzięki temu nie przestrzeli celu zwykłym
    marszem. Teleportacje i inne niekorzystne zdarzenia specjalne nie korzystają
    z tej ochrony.
    """
    wiadomosci: List[str] = []
    nazwa_celu = "ręczny kierunek"
    pozycja_celu: Optional[Tuple[float, float]] = None

    if ustawienia.tryb_sterowania == "automatyczny":
        nazwa_celu, pozycja_celu, komunikaty_o_celu = wybierz_cel_nawigacji(bohater, ustawienia, elementy)
        wiadomosci.extend(komunikaty_o_celu)

        if liczba_krokow % ODSTEP_MIEDZY_KOREKTAMI_POLOZENIA == 0:
            kat_jaki_chce = kat_do_celu(bohater.pozycja(), pozycja_celu)
            limit_spadku = limit_bledu_nawigacji(bohater, ustawienia)
            blad_nawigacji = random.uniform(-limit_spadku, limit_spadku)
            bohater.kat = normalizuj_kat(kat_jaki_chce + blad_nawigacji)
            wiadomosci.append(
                f"Automatyczny zwiad wykonuje korekcję kierunku, bo to krok {liczba_krokow} "
                f"i korekcja odbywa się co {ODSTEP_MIEDZY_KOREKTAMI_POLOZENIA} kroków. "
                f"Aktualny cel nawigacji: {nazwa_celu}. "
                f"Idealny kąt: {kat_jaki_chce:.1f} stopni. "
                f"Błąd nawigacji: {blad_nawigacji:+.1f} stopnia "
                f"(maksymalnie ±{limit_spadku}°, {opis_bledu_nawigacji(limit_spadku)}). "
                f"Przyjęty kąt ruchu: {bohater.kat:.1f} stopni."
            )
        else:
            kroki_do_nastepnego = ODSTEP_MIEDZY_KOREKTAMI_POLOZENIA - (liczba_krokow % ODSTEP_MIEDZY_KOREKTAMI_POLOZENIA)
            wiadomosci.append(
                f"Automatyczny zwiad nie koryguje kąta w tym kroku. "
                f"Korekcja zwykłej drogi następuje co {ODSTEP_MIEDZY_KOREKTAMI_POLOZENIA} kroków; "
                f"następna za {kroki_do_nastepnego} krok/kroki. "
                f"Aktualny cel nawigacji: {nazwa_celu}. "
                f"Bohater utrzymuje poprzedni kąt {bohater.kat:.1f} stopni."
            )
    else:
        wiadomosci.append(f"Bohater idzie pod kątem {bohater.kat:.1f} stopni.")

    speed = aktualna_predkosc(bohater, ustawienia, pogoda)
    stara_pozycja = bohater.pozycja()

    cel = (ustawienia.cel_x, ustawienia.cel_y)
    dystans_do_celu = odleglosc(stara_pozycja, cel)
    if nazwa_celu == "główny cel wyprawy" and dystans_do_celu <= 20.0 and speed > dystans_do_celu:
        wiadomosci.append(
            f"Końcówka trasy: bohater jest {dystans_do_celu:.2f} jednostki od celu, "
            f"a planowany ruch miał długość {speed:.2f}. Ruch zostaje skrócony "
            "do dokładnej pozostałej odległości, aby nie przestrzelić celu."
        )
        speed = dystans_do_celu

    bohater.x, bohater.y = przesun_punkt(bohater.x, bohater.y, bohater.kat, speed)
    wiadomosci.append(
        f"Prędkość w tym kroku: {speed:.2f}. "
        f"Ruch z ({stara_pozycja[0]:.1f}, {stara_pozycja[1]:.1f}) do {bohater.pozycja_tekst()}."
    )

    wiadomosci.extend(zuzyj_zasoby(bohater, ustawienia, pogoda))
    wiadomosci.extend(wymus_granice_swiata(bohater, ustawienia))
    return wiadomosci

def wykonaj_polowanie(bohater: Bohater, ustawienia: UstawieniaWyprawy) -> List[str]:
    """
    Wykonuje polowanie.

    Polowanie zużywa jedną strzałę i wytrzymałość. Sukces daje więcej jedzenia
    niż zwykłe znalezienie roślin, ale porażka oznacza stratę czasu i zasobów.
    """
    wiadomosci: List[str] = []

    if bohater.zasoby.strzaly <= 0:
        bohater.zasoby.wytrzymalosc -= 3
        wiadomosci.append("Bohater chciał polować, ale nie ma strzał. Wytrzymałość -3.")
        bohater.zasoby.zacisk()
        return wiadomosci

    bohater.zasoby.strzaly -= 1
    bohater.zasoby.wytrzymalosc -= 5

    modyfikator_terenu = 0.10 if ustawienia.typ_terenu in ("lasy mirkwood", "rowniny rohanu") else -0.05
    szansa_sukcesu = 0.62 + modyfikator_terenu
    if random.random() < szansa_sukcesu:
        zdobyte_pozywienie = random.randint(6, 12)
        bohater.zasoby.jedzenie += zdobyte_pozywienie
        wiadomosci.append(
            f"Polowanie udane: strzały -1, wytrzymałość -5, jedzenie +{zdobyte_pozywienie}."
        )
    else:
        bohater.zasoby.witalnosc -= 3
        wiadomosci.append("Polowanie nieudane: strzały -1, wytrzymałość -5, witalność -3.")

    bohater.zasoby.zacisk()
    return wiadomosci



def wykonaj_przeszukiwanie(bohater: Bohater) -> List[str]:
    """
    Pozwala szukać wody, jadalnych roślin albo drobnych zapasów.

    Akcja jest mniej ryzykowna niż polowanie, ale zwykle daje mniejszy zysk.
    """
    wiadomosci: List[str] = []
    bohater.zasoby.wytrzymalosc -= 4

    zwijaj = random.random()
    if zwijaj < 0.40:
        woda = random.randint(3, 7)
        bohater.zasoby.woda += woda
        wiadomosci.append(f"Znaleziono czysty strumień: picie +{woda}, wytrzymałość -4.")
    elif zwijaj < 0.75:
        jedzenie = random.randint(2, 6)
        bohater.zasoby.jedzenie += jedzenie
        wiadomosci.append(f"Zebrano jadalne rośliny: jedzenie +{jedzenie}, wytrzymałość -4.")
    elif zwijaj < 0.90:
        bohater.zasoby.zdrowie -= 4
        wiadomosci.append("Część roślin była gorzka i szkodliwa: zdrowie -4, wytrzymałość -4.")
    else:
        strzaly = random.randint(1, 2)
        bohater.zasoby.strzaly += strzaly
        wiadomosci.append(f"Znaleziono stare strzały w trawie: strzały +{strzaly}, wytrzymałość -4.")

    bohater.zasoby.zacisk()
    return wiadomosci



def wykonaj_odpoczynek(bohater: Bohater) -> List[str]:
    """
    Pozwala bohaterowi odpocząć.

    Odpoczynek nie przesuwa bohatera, ale poprawia wytrzymałość, witalność
    i czasem zdrowie. Zużywa jedzenie i picie, bo bohater robi postój.
    """
    wiadomosci: List[str] = []
    bohater.zasoby.jedzenie -= 1
    bohater.zasoby.woda -= 1
    bohater.zasoby.wytrzymalosc += 15
    bohater.zasoby.witalnosc += 10

    if random.random() < 0.35:
        bohater.zasoby.zdrowie += 5
        wiadomosci.append("Spokojny odpoczynek przy ognisku: zdrowie +5.")

    if bohater.kon is not None:
        bohater.kon.wytrzymalosc += 10
        bohater.kon.zdrowie += 3
        bohater.kon.zacisk()
        wiadomosci.append("Koń odpoczął razem z bohaterem: zdrowie konia +3, wytrzymałość konia +10.")

    wiadomosci.append("Odpoczynek: jedzenie -1, picie -1, wytrzymałość +15, witalność +10.")
    bohater.zasoby.zacisk()
    return wiadomosci


# -----------------------------------------------------------------------------
# Pogoda, zdarzenia losowe i elementy świata
# -----------------------------------------------------------------------------


def wybierz_poczatkowa_pogode() -> str:
    """
    Losuje pogodę początkową.
    """
    return random.choice(list(USTAWIENIA_POGODY.keys()))


def zaplanowana_nastepna_zmiana_pogody(aktualny_krok: int, ustawienia: UstawieniaWyprawy) -> int:
    """
    Wyznacza krok następnej zmiany pogody.

    Poziom trudności wpływa na częstość zmian pogody:
    - łatwy: pogoda zmienia się rzadziej,
    - normalny: zwykle co 4-5 kroków,
    - trudny: pogoda zmienia się częściej.

    Dokładny krok następnej zmiany nie jest wypisywany w terminalu.
    """
    trudnosc_info = USTAWIENIA_TRUDNOSCI[ustawienia.trudnosc]
    minimalny_odstep = int(trudnosc_info.get("minimalny_interwal_pomiaru_pogody", MINIMALNY_ODSTEP_ZMIAN_POGODY))
    maksymalny_odstep = int(trudnosc_info.get("maksymalny_interwal_pomiaru_pogody", MAKSYMALNY_ODSTEP_ZMIAN_POGODY))
    odstep = random.randint(minimalny_odstep, maksymalny_odstep)
    return aktualny_krok + odstep


def mozliwa_zmiana_pogody(
    liczba_krokow: int,
    konkretna_pogoda: str,
    kolejny_etap_zmiany_pogody: int,
    ustawienia: UstawieniaWyprawy,
) -> Tuple[str, List[str], int]:
    """
    Zmienia pogodę w zaplanowanym kroku.

    Funkcja zwraca trzy wartości:
    - aktualną lub nową pogodę,
    - listę komunikatów do terminala,
    - krok kolejnej zaplanowanej zmiany pogody.
    """
    wiadomosci: List[str] = []

    if liczba_krokow == 1:
        wiadomosci.append(f"Pogoda na początku etapu: {konkretna_pogoda}.")
        return konkretna_pogoda, wiadomosci, kolejny_etap_zmiany_pogody

    if liczba_krokow >= kolejny_etap_zmiany_pogody:
        mozliwa_pogoda = [pogoda for pogoda in USTAWIENIA_POGODY if pogoda != konkretna_pogoda]
        nowa_pogoda = random.choice(mozliwa_pogoda)
        nastepny_krok = zaplanowana_nastepna_zmiana_pogody(liczba_krokow, ustawienia)
        wiadomosci.append(f"Zmiana pogody: {konkretna_pogoda} -> {nowa_pogoda}.")
        return nowa_pogoda, wiadomosci, nastepny_krok

    return konkretna_pogoda, wiadomosci, kolejny_etap_zmiany_pogody


def wez_punkty_teleportacji_czarodzieja(ustawienia: UstawieniaWyprawy) -> List[Tuple[str, str, float, float]]:
    """
    Zwraca zdefiniowane punkty mapy, do których czarodzieje mogą teleportować bohatera.

    Punkty odpowiadają ważnym miejscom świata, dlatego po teleportacji można
    wymusić logiczną akcję: handel, odpoczynek, przeszukanie ruin, przeprawę
    przez bagno, próbę oswojenia konia albo zbieranie jedzenia.
    """
    s = ustawienia.rozmiar_swiata
    return [
        ("Chata Beorna", "kupiec", -0.55 * s, 0.40 * s),
        ("Gospoda Pod Rozbrykanym Kucykiem", "kupiec", 0.20 * s, -0.58 * s),
        ("Źródło Nimrodel", "odpoczynek", -0.15 * s, 0.55 * s),
        ("Polana dzikich koni", "kon", 0.45 * s, 0.10 * s),
        ("Martwe Bagno", "niebezpieczenstwo", -0.25 * s, -0.30 * s),
        ("Jagodowy zagajnik", "jedzenie", 0.52 * s, -0.22 * s),
        ("Ruiny starej strażnicy", "skarb", -0.68 * s, -0.05 * s),
    ]


def stworz_spotkania_czarodzieja(
    ustawienia: UstawieniaWyprawy,
    zajete_kroki: Optional[set[int]] = None,
) -> List[SpotkanieCzarodzieja]:
    """
    Losuje dwa zaplanowane spotkania z nieprzychylnymi czarodziejami.

    Pierwsze spotkanie występuje najpóźniej w 25 kroku. Drugie jest losowane
    między 100 a 150 krokiem. Same kroki są ustalane na początku wyprawy,
    więc przebieg jest konsekwentny w całej symulacji.
    """
    if zajete_kroki is None:
        zajete_kroki = set()

    imiona_czarodziei = ["Saruman Biały", "Alatar Błękitny"]
    random.shuffle(imiona_czarodziei)

    cel = (ustawienia.cel_x, ustawienia.cel_y)
    punkty_teleportacji = wez_punkty_teleportacji_czarodzieja(ustawienia)

    # Czarodzieje mają utrudniać dotarcie do celu, więc wybieramy raczej punkty
    # odległe od celu. Nadal pozostaje losowość, ale z wyraźnym efektem fabularnym.
    punkty_teleportacji.sort(
        key=lambda point: odleglosc((point[2], point[3]), cel),
        reverse=True,
    )
    punkty_odlegle = punkty_teleportacji[: max(2, min(4, len(punkty_teleportacji)))]
    wybrane_punkty = random.sample(punkty_odlegle, 2)

    if ustawienia.max_kroki == LIMIT_KROKOW:
        pierwszy_krok = wybierz_krok_nie_pokrywajacy(5, 25, zajete_kroki)
        drugi_krok = wybierz_krok_nie_pokrywajacy(100, 150, zajete_kroki)
    else:
        # Dla krótkich wypraw pierwsze spotkanie nadal powinno zdążyć wystąpić.
        pierwsza_gorna = min(25, ustawienia.max_kroki)
        if pierwsza_gorna < 5:
            pierwsza_gorna = 5
        pierwszy_krok = wybierz_krok_nie_pokrywajacy(5, pierwsza_gorna, zajete_kroki)

        # Drugie spotkanie ma logikę długiej podróży. Jeśli limit jest krótszy
        # niż 100 kroków, pozostaje zaplanowane między 100 a 150, ale nie zdąży
        # wystąpić przed zwykłym końcem wyprawy.
        if ustawienia.max_kroki >= 100:
            druga_gorna = min(150, ustawienia.max_kroki)
            if druga_gorna < 100:
                druga_gorna = 150
            drugi_krok = wybierz_krok_nie_pokrywajacy(100, druga_gorna, zajete_kroki)
        else:
            drugi_krok = wybierz_krok_nie_pokrywajacy(100, 150, zajete_kroki)

    return [
        SpotkanieCzarodzieja(
            liczba_krokow=pierwszy_krok,
            imie_czarodzieja=imiona_czarodziei[0],
            nazwa_celu_podrozy=wybrane_punkty[0][0],
            rodzaj_celu_podrozy=wybrane_punkty[0][1],
            cel_podrozy_x=wybrane_punkty[0][2],
            cel_podrozy_y=wybrane_punkty[0][3],
        ),
        SpotkanieCzarodzieja(
            liczba_krokow=drugi_krok,
            imie_czarodzieja=imiona_czarodziei[1],
            nazwa_celu_podrozy=wybrane_punkty[1][0],
            rodzaj_celu_podrozy=wybrane_punkty[1][1],
            cel_podrozy_x=wybrane_punkty[1][2],
            cel_podrozy_y=wybrane_punkty[1][3],
        ),
    ]


def wybierz_krok_nie_pokrywajacy(
    minimum: int,
    maximum: int,
    zajete_kroki: Optional[set[int]] = None,
) -> int:
    """
    Losuje krok z przedziału tak, aby nie pokrywał się z innymi wydarzeniami.

    zajete_kroki zawiera kroki już zajęte przez zaplanowane zdarzenia,
    np. czarodziejów, konie albo pozytywne spotkania. Funkcja dopisuje
    wylosowany krok do tego zbioru, aby kolejne zdarzenia nie dostały tej
    samej tury.
    """
    if zajete_kroki is None:
        zajete_kroki = set()

    dostepne_kroki = [krok for krok in range(minimum, maximum + 1) if krok not in zajete_kroki]
    if dostepne_kroki:
        wybrany_krok = random.choice(dostepne_kroki)
    else:
        # Sytuacja awaryjna: zakres jest całkowicie zajęty. W praktyce nie
        # powinno się to zdarzyć przy obecnej liczbie zdarzeń.
        wybrany_krok = random.randint(minimum, maximum)

    zajete_kroki.add(wybrany_krok)
    return wybrany_krok


def stworz_zasadzka_orkow(zajete_kroki: Optional[set[int]] = None) -> ZasadzkaOrkow:
    """
    Losuje krok zasadzki orków.

    Parametry:
    - zajete_kroki: zbiór kroków zajętych przez inne zaplanowane zdarzenia.

    Zwraca obiekt ZasadzkaOrkow. Samo zdarzenie zostanie wykonane później w pętli
    symulacji, gdy numer kroku będzie równy liczba_krokow.
    """
    if zajete_kroki is None:
        zajete_kroki = set()

    return ZasadzkaOrkow(
        liczba_krokow=wybierz_krok_nie_pokrywajacy(
            MINIMALNA_ZASADZKA_ORKOW,
            MAKSYMALNA_ZASADZKA_ORKOW,
            zajete_kroki,
        )
    )


def stworz_spotkanie_potwora(
    zajete_kroki: Optional[set[int]] = None,
) -> List[SpotkanieMitycznegoPotwora]:
    """
    Losuje dwa zaplanowane spotkania z mitycznymi potworami.

    Parametry:
    - zajete_kroki: zbiór kroków zajętych przez inne zaplanowane zdarzenia.

    Pierwszy potwór pojawia się między 50. a 100. krokiem, a drugi między
    200. a 250. krokiem. Program wybiera dwa różne potwory z listy.
    """
    if zajete_kroki is None:
        zajete_kroki = set()

    potwory = [
        "Balrog z Morii",
        "Szeloba",
        "Smok z Północnych Pustkowi",
        "Upiór Kurhanu",
    ]
    wybrane = random.sample(potwory, 2)

    return [
        SpotkanieMitycznegoPotwora(
            liczba_krokow=wybierz_krok_nie_pokrywajacy(
                MINIMALNY_PIERWSZY_KROK_POTWORA,
                MAKSYMALNY_PIERWSZY_KROK_POTWORA,
                zajete_kroki,
            ),
            imie_potwora=wybrane[0],
        ),
        SpotkanieMitycznegoPotwora(
            liczba_krokow=wybierz_krok_nie_pokrywajacy(
                MINIMALNY_DRUGI_KROK_POTWORA,
                MAKSYMALNY_DRUGI_KROK_POTWORA,
                zajete_kroki,
            ),
            imie_potwora=wybrane[1],
        ),
    ]


def stworz_spotkanie_elfa() -> SpotkanieElfow:
    """
    Tworzy zaplanowane spotkanie z leśnymi elfami.

    Spotkanie zawsze przypada na 101. krok wyprawy. Krok 101 jest wcześniej
    wpisywany do zbioru zajete_kroki, żeby inne losowane wydarzenia nie
    otrzymały tej samej tury.
    """
    return SpotkanieElfow(liczba_krokow=SPOTKANIE_Z_ELFEM)


def drukuj_powiadomienie_o_zasadzce_orkow(zasadzka: ZasadzkaOrkow) -> None:
    """
    Informuje użytkownika, że w wyprawie może pojawić się zasadzka orków.
    """
    print(
        "Na trasie może dojść do zasadzki orków. "
        "Jeśli się wydarzy, bohater zostanie zmuszony do ucieczki w przeciwnym kierunku.\n"
    )


def drukuj_powiadomienie_o_spotkaniu_potwora(spotkanie_potworow: List[SpotkanieMitycznegoPotwora]) -> None:
    """
    Informuje użytkownika o mitycznych potworach bez zdradzania dokładnych kroków.
    """
    imiona_potworow = ", ".join(spotkanie.imie_potwora for spotkanie in spotkanie_potworow)
    print(
        "W długiej wyprawie mogą pojawić się mityczne potwory: "
        f"{imiona_potworow}. Walka z nimi może przenieść bohatera daleko od celu.\n"
    )


def drukuj_powiadomienie_o_spotkaniu_elfa(spotkanie: SpotkanieElfow) -> None:
    """
    Informuje o stałym spotkaniu z leśnymi elfami w 101. kroku.
    """
    print(
        f"W {spotkanie.liczba_krokow}. kroku może dojść do spotkania z leśnymi elfami. "
        "Elfy pomogą zasobami, ale narzucą kierunek ruchu na 10 kroków.\n"
    )


def stworz_spotkanie_konia(
    zajete_kroki: Optional[set[int]] = None,
) -> List[SpotkanieKonia]:
    """
    Losuje trzy zaplanowane okazje spotkania dzikiego konia.

    Okazje pojawiają się w przedziałach: 30-50, 120-150 oraz 200-300 krok.
    Pierwsza próba jest trudna, druga łatwiejsza, a trzecia daje bardzo dużą
    szansę, ponieważ bohater ma już większe doświadczenie na szlaku.
    Kroki są losowane tak, aby nie pokrywały się z innymi zaplanowanymi
    wydarzeniami wyprawy.
    """
    if zajete_kroki is None:
        zajete_kroki = set()

    return [
        SpotkanieKonia(
            liczba_krokow=wybierz_krok_nie_pokrywajacy(30, 50, zajete_kroki),
            szansa_sukcesu=0.30,
            deskrypcja="pierwszy tabun dzikich koni",
        ),
        SpotkanieKonia(
            liczba_krokow=wybierz_krok_nie_pokrywajacy(120, 150, zajete_kroki),
            szansa_sukcesu=0.60,
            deskrypcja="druga okazja na spokojniejszej polanie",
        ),
        SpotkanieKonia(
            liczba_krokow=wybierz_krok_nie_pokrywajacy(200, 300, zajete_kroki),
            szansa_sukcesu=0.85,
            deskrypcja="trzecia okazja przy starym trakcie Rohirrimów",
        ),
    ]


def zrealizuj_zaplanowane_spotkanie_kon(
    liczba_krokow: int,
    bohater: Bohater,
    spotkania_konia: List[SpotkanieKonia],
) -> List[str]:
    """
    Uruchamia zaplanowaną okazję oswojenia konia, jeśli wypada w danym kroku.

    Spotkanie konia nie zależy od stałego punktu mapy. Jest to dodatkowa szansa,
    która pojawia się podczas długiej podróży.
    """
    wiadomosci: List[str] = []

    for spotkanie in spotkania_konia:
        if spotkanie.wywolane or liczba_krokow < spotkanie.liczba_krokow:
            continue

        spotkanie.wywolane = True
        wiadomosci.append(
            f"Okazja na konia: {spotkanie.deskrypcja}. "
            f"Szansa oswojenia wynosi {int(spotkanie.szansa_sukcesu * 100)}%."
        )

        if bohater.kon is not None:
            bohater.kon.wytrzymalosc += 8
            bohater.kon.zdrowie += 4
            bohater.kon.zacisk()
            wiadomosci.append(
                "Bohater ma już konia. Spotkanie tabunu uspokoiło wierzchowca: "
                "zdrowie konia +4, wytrzymałość konia +8."
            )
        else:
            wiadomosci.extend(sprobuj_oswoic_konia(bohater, spotkanie.szansa_sukcesu))

        return wiadomosci

    return wiadomosci


def drukuj_powiadomienie_o_spotkaniu_konia(spotkania_konia: List[SpotkanieKonia]) -> None:
    """
    Informuje użytkownika o możliwości znalezienia konia bez zdradzania kroków.
    """
    print(
        "Podczas dłuższej wyprawy mogą pojawić się trzy okazje oswojenia konia. "
        "Pierwsza jest najtrudniejsza, druga łatwiejsza, a trzecia najbardziej sprzyjająca.\n"
    )


def opcje_pozytywnych_postaci(ustawienia: UstawieniaWyprawy) -> List[Tuple[str, str, str]]:
    """
    Tworzy listę możliwych pozytywnych spotkań zależnych od misji i terenu.

    Każda opcja składa się z: imienia postaci, opisu lokacji oraz stylu nagrody.
    Dzięki temu inne postacie pojawiają się np. w Rohanie, inne w Mirkwood,
    a jeszcze inne przy misji związanej z Rivendell albo Morią.
    """
    opcje_misji: Dict[str, List[Tuple[str, str, str]]] = {
        "poselstwo do rivendell": [
            ("Elrond", "gościniec prowadzący ku Rivendell", "eliksiry"),
            ("Glorfindel", "bród na drodze do doliny elfów", "strzaly"),
            ("Arwena", "cichy trakt elfickich posłańców", "woda_i_witalnosc"),
        ],
        "zwiad w morii": [
            ("Gimli", "kamienny próg dawnego traktu krasnoludów", "strzaly"),
            ("Gandalf", "ciemny korytarz przed wejściem do Morii", "eliksiry"),
            ("Balin", "opuszczona komnata kronik krasnoludów", "dukaty"),
        ],
        "ziola dla gondoru": [
            ("Aragorn", "polowy posterunek Strażników Gondoru", "eliksiry"),
            ("Faramir", "leśny obóz ludzi Ithilien", "zapasy"),
            ("Ioreth", "leczniczy punkt na drodze do Minas Tirith", "zdrowie"),
        ],
        "tropienie golluma": [
            ("Sam", "mała kryjówka przy mokrym trakcie", "zapasy"),
            ("Frodo", "kamienisty zakręt przy śladach Golluma", "witalnosc"),
            ("Aragorn", "ślady tropiciela przy starym ognisku", "eliksiry"),
        ],
        "wlasny cel": [
            ("Bilbo", "przydrożna nora pełna opowieści", "dukaty"),
            ("Gandalf", "samotny kamień milowy", "eliksiry"),
            ("Legolas", "leśny punkt obserwacyjny", "strzaly"),
        ],
    }

    opcje_terenu: Dict[str, List[Tuple[str, str, str]]] = {
        "rowniny rohanu": [
            ("Éomer", "szeroka równina Rohanu", "strzaly"),
            ("Éowina", "obóz Rohirrimów przy trawiastym wzgórzu", "zdrowie"),
            ("Théoden", "królewski postój jeźdźców", "dukaty"),
        ],
        "lasy mirkwood": [
            ("Legolas", "głęboki trakt wśród drzew Mirkwood", "strzaly"),
            ("Thranduil", "elficka strażnica pod koronami drzew", "dukaty"),
            ("Radagast", "leśna chata pełna ziół i ptaków", "eliksiry"),
        ],
        "gory mgliste": [
            ("Gimli", "skalna półka w Górach Mglistych", "strzaly"),
            ("Gandalf", "przełęcz spowita mgłą", "eliksiry"),
            ("Thorin", "dawny krasnoludzki punkt odpoczynku", "dukaty"),
        ],
        "martwe bagna": [
            ("Faramir", "suchsza wyspa na skraju bagien", "zapasy"),
            ("Sam", "bezpieczne miejsce ukryte w trzcinach", "jedzenie"),
            ("Frodo", "bladoniebieskie światło nad mokradłami", "witalnosc"),
        ],
    }

    opcje = []
    opcje.extend(opcje_misji.get(ustawienia.typ_misji, []))
    opcje.extend(opcje_terenu.get(ustawienia.typ_terenu, []))

    if not opcje:
        opcje.append(("Gandalf", "nieznany trakt Śródziemia", "eliksiry"))
    return opcje


def stworz_pozytywne_spotkanie(
    ustawienia: UstawieniaWyprawy,
    zajete_kroki: Optional[set[int]] = None,
) -> PozytywneSpotkanie:
    """
    Losuje jedno pozytywne spotkanie między 30. a 60. krokiem wyprawy.

    Krok jest ustalany na początku wyprawy i nie pokrywa się z innymi
    zaplanowanymi wydarzeniami. Postać jest wybierana z puli zależnej od
    misji i dominującego terenu.
    """
    if zajete_kroki is None:
        zajete_kroki = set()

    liczba_krokow = wybierz_krok_nie_pokrywajacy(30, 60, zajete_kroki)
    imie_bohatera, opis_lokalizacji, styl_nagrod = random.choice(
        opcje_pozytywnych_postaci(ustawienia)
    )

    return PozytywneSpotkanie(
        liczba_krokow=liczba_krokow,
        imie_bohatera=imie_bohatera,
        opis_lokalizacji=opis_lokalizacji,
        styl_nagrod=styl_nagrod,
    )


def drukuj_spotkanie_pozytywne(spotkanie: PozytywneSpotkanie) -> None:
    """
    Informuje o pozytywnych spotkaniach bez zdradzania dokładnego kroku.
    """
    print(
        "W pierwszej części wyprawy może pojawić się pozytywne spotkanie "
        "z bohaterem dobranym do misji i terenu. Dokładny moment pozostaje niespodzianką.\n"
    )


def dodaj_zaplanowane_spotkanie_pozytywne(
    liczba_krokow: int,
    bohater: Bohater,
    ustawienia: UstawieniaWyprawy,
    spotkanie: PozytywneSpotkanie,
) -> List[str]:
    """
    Uruchamia pozytywne spotkanie z bohaterem Tolkienowskim, jeśli wypada w tym kroku.

    Spotkanie zawsze daje rzeczywisty bonus: dukaty, strzały, jedzenie, picie
    albo eliksiry poprawiające parametry przeżyciowe.
    """
    if spotkanie.wywolane or liczba_krokow < spotkanie.liczba_krokow:
        return []

    spotkanie.wywolane = True
    imie_bohatera, opis_lokalizacji, styl_nagrod = wybierz_pozytywne_spotkanie_dla_bohatera(
        bohater,
        ustawienia,
        spotkanie,
    )
    wiadomosci: List[str] = []
    wiadomosci.append(
        f"Pozytywne spotkanie: {imie_bohatera} w lokacji: "
        f"{opis_lokalizacji}."
    )
    wiadomosci.append(
        "Dobór tej postaci wynika z wybranej misji i terenu wyprawy. "
        f"Misja: {ustawienia.typ_misji}, teren: {ustawienia.typ_terenu}. "
        "Program pilnuje, aby pozytywni bohaterowie nie powtarzali się na trasie."
    )
    wiadomosci.extend(dodaj_pozytywna_nagrode(bohater, styl_nagrod, imie_bohatera))
    return wiadomosci


def dodaj_pozytywna_nagrode(bohater: Bohater, styl_nagrod: str, imie_bohatera: str) -> List[str]:
    """
    Przyznaje bonus za pozytywne spotkanie.

    Parametry:
    - bohater: bohater, który otrzymuje nagrodę,
    - styl_nagrod: typ nagrody wynikający z misji i terenu,
    - imie_bohatera: imię spotkanej postaci.

    Eliksiry nie są już zużywane natychmiast. Trafiają do ekwipunku jako
    osobne zasoby: eliksir zdrowia, eliksir wytrzymałości i eliksir witalności.
    Gdy któryś parametr spadnie krytycznie nisko, mechanizm ratunkowy używa
    odpowiedniego eliksiru w pierwszej kolejności.
    """
    wiadomosci: List[str] = []

    if styl_nagrod == "eliksiry":
        bohater.zasoby.eliksir_zycia += 1
        bohater.zasoby.eliksir_wytrzymalosci += 1
        bohater.zasoby.eliksir_witalnosci += 1
        wiadomosci.append(
            f"{imie_bohatera} przekazał zestaw eliksirów do ekwipunku: "
            "eliksir zdrowia +1, eliksir wytrzymałości +1, eliksir witalności +1. "
            "Zostaną użyte automatycznie podczas ratowania parametrów."
        )
    elif styl_nagrod == "strzaly":
        strzaly = random.randint(4, 9)
        dukaty = random.randint(5, 16)
        bohater.zasoby.strzaly += strzaly
        bohater.zasoby.dukaty += dukaty
        bohater.zasoby.eliksir_wytrzymalosci += 1
        wiadomosci.append(
            f"{imie_bohatera} wzmocnił ekwipunek: strzały +{strzaly}, "
            f"dukaty +{dukaty}, eliksir wytrzymałości +1."
        )
    elif styl_nagrod == "dukaty":
        dukaty = random.randint(18, 40)
        strzaly = random.randint(1, 4)
        bohater.zasoby.dukaty += dukaty
        bohater.zasoby.strzaly += strzaly
        bohater.zasoby.eliksir_zycia += 1
        wiadomosci.append(
            f"{imie_bohatera} przekazał zapłatę i opatrunki: dukaty +{dukaty}, "
            f"strzały +{strzaly}, eliksir zdrowia +1."
        )
    elif styl_nagrod == "zapasy":
        jedzenie = random.randint(12, 24)
        woda = random.randint(12, 24)
        bohater.zasoby.jedzenie += jedzenie
        bohater.zasoby.woda += woda
        bohater.zasoby.eliksir_witalnosci += 1
        wiadomosci.append(
            f"{imie_bohatera} uzupełnił prowiant: jedzenie +{jedzenie}, "
            f"picie +{woda}, eliksir witalności +1."
        )
    elif styl_nagrod == "woda_i_witalnosc":
        woda = random.randint(16, 30)
        dukaty = random.randint(6, 18)
        bohater.zasoby.woda += woda
        bohater.zasoby.dukaty += dukaty
        bohater.zasoby.eliksir_witalnosci += 1
        wiadomosci.append(
            f"{imie_bohatera} podał wodę z elfickiego źródła: picie +{woda}, "
            f"dukaty +{dukaty}, eliksir witalności +1."
        )
    elif styl_nagrod == "zdrowie":
        jedzenie = random.randint(8, 18)
        bohater.zasoby.jedzenie += jedzenie
        bohater.zasoby.eliksir_zycia += 1
        wiadomosci.append(
            f"{imie_bohatera} opatrzył rany i dał prowiant: eliksir zdrowia +1, "
            f"jedzenie +{jedzenie}."
        )
    elif styl_nagrod == "jedzenie":
        jedzenie = random.randint(18, 32)
        bohater.zasoby.jedzenie += jedzenie
        bohater.zasoby.eliksir_wytrzymalosci += 1
        wiadomosci.append(
            f"{imie_bohatera} podzielił się lembasami i radą: jedzenie +{jedzenie}, "
            "eliksir wytrzymałości +1."
        )
    elif styl_nagrod == "witalnosc":
        dukaty = random.randint(6, 18)
        bohater.zasoby.dukaty += dukaty
        bohater.zasoby.eliksir_witalnosci += 1
        wiadomosci.append(
            f"{imie_bohatera} podniósł morale bohatera: eliksir witalności +1, "
            f"dukaty +{dukaty}."
        )
    else:
        bohater.zasoby.eliksir_zycia += 1
        bohater.zasoby.eliksir_wytrzymalosci += 1
        bohater.zasoby.eliksir_witalnosci += 1
        wiadomosci.append(
            f"{imie_bohatera} udzielił ogólnej pomocy: eliksir zdrowia +1, "
            "eliksir wytrzymałości +1, eliksir witalności +1."
        )

    bohater.zasoby.zacisk()
    wiadomosci.extend(wymus_limit_przechowywania(bohater))
    return wiadomosci


def drukuj_harmonogram_czarodzieja(spotkania: List[SpotkanieCzarodzieja]) -> None:
    """
    Informuje, że czarodzieje są częścią wyprawy.

    Dokładne kroki spotkań są losowane na początku, ale nie są wypisywane,
    aby użytkownik nie znał z góry momentu teleportacji.
    """
    imiona = ", ".join(spotkanie.imie_czarodzieja for spotkanie in spotkania)
    print(
        "Na szlaku mogą pojawić się nieprzychylni czarodzieje "
        f"({imiona}). Ich interwencje zostały wylosowane, ale pozostają niespodzianką.\n"
    )


def zaznacz_element_swiata_jako_odwiedzony(elementy: List[ElementSwiata], nazwa_elementu: str) -> None:
    """
    Oznacza element świata jako odwiedzony.

    Funkcja jest używana po teleportacji przez czarodzieja. Dzięki temu bohater
    nie uruchamia natychmiast drugi raz tego samego punktu w następnym kroku.
    """
    for element in elementy:
        if element.nazwa == nazwa_elementu:
            element.odwiedzone = True
            return


def dodaj_zaplanowane_spotkania_czarodzieja(
    liczba_krokow: int,
    bohater: Bohater,
    ustawienia: UstawieniaWyprawy,
    elementy: List[ElementSwiata],
    spotkania: List[SpotkanieCzarodzieja],
) -> List[str]:
    """
    Sprawdza, czy w danym kroku ma wystąpić spotkanie z czarodziejem.

    Jeśli tak, bohater zostaje teleportowany do zaplanowanego punktu mapy,
    traci część sił przez działanie czaru i musi wykonać akcję wymuszoną
    przez miejsce, do którego trafił.
    """
    wiadomosci: List[str] = []

    for spotkanie in spotkania:
        if spotkanie.wywolane or liczba_krokow < spotkanie.liczba_krokow:
            continue

        spotkanie.wywolane = True
        stara_pozycja = bohater.pozycja()
        bohater.x = ogranicz_do_granic_swiata(spotkanie.cel_podrozy_x, ustawienia.rozmiar_swiata)
        bohater.y = ogranicz_do_granic_swiata(spotkanie.cel_podrozy_y, ustawienia.rozmiar_swiata)
        bohater.kat = kat_do_celu(bohater.pozycja(), (ustawienia.cel_x, ustawienia.cel_y))

        strata_wytrzymalosci = random.randint(6, 11)
        strata_witalnosci = random.randint(4, 9)
        bohater.zasoby.wytrzymalosc -= strata_wytrzymalosci
        bohater.zasoby.witalnosc -= strata_witalnosci

        wiadomosci.append(
            f"Spotkanie z nieprzychylnym czarodziejem: {spotkanie.imie_czarodzieja}. "
            "Czarodziej zakłóca drogę bohatera."
        )
        wiadomosci.append(
            f"Teleportacja: z ({stara_pozycja[0]:.1f}, {stara_pozycja[1]:.1f}) "
            f"do punktu '{spotkanie.nazwa_celu_podrozy}' "
            f"({bohater.x:.1f}, {bohater.y:.1f})."
        )
        wiadomosci.append(
            f"Koszt działania czaru: wytrzymałość -{strata_wytrzymalosci}, "
            f"witalność -{strata_witalnosci}."
        )

        zaznacz_element_swiata_jako_odwiedzony(elementy, spotkanie.nazwa_celu_podrozy)
        wiadomosci.extend(
            zastosuj_srodek_przymusowego_ustalenia_miejsca_pobytu(
                bohater,
                ustawienia,
                spotkanie.nazwa_celu_podrozy,
                spotkanie.rodzaj_celu_podrozy,
            )
        )
        wiadomosci.append(
            f"Po teleportacji bohater kontynuuje wyprawę z nowego punktu. "
            f"Nowy kąt w stronę celu: {bohater.kat:.1f} stopni."
        )

        bohater.zasoby.zacisk()
        if bohater.kon is not None:
            bohater.kon.zacisk()
        return wiadomosci

    return wiadomosci


def wybierz_punkt_pol_swiata_od_celu(ustawienia: UstawieniaWyprawy) -> Tuple[float, float, float]:
    """
    Wybiera punkt oddalony od celu o połowę szerokości świata.

    Parametry:
    - ustawienia: ustawienia wyprawy z rozmiarem świata oraz współrzędnymi celu.

    W programie świat ma zakres od -rozmiar_swiata do +rozmiar_swiata, więc jego pełna
    szerokość wynosi 2 * rozmiar_swiata. Połowa tej szerokości to rozmiar_swiata.
    Funkcja losuje taki kierunek, aby punkt pozostał w granicach mapy.
    """
    promien = float(ustawienia.rozmiar_swiata)
    cel_x = ustawienia.cel_x
    cel_y = ustawienia.cel_y

    for _ in range(300):
        kat = random.uniform(0.0, 360.0)
        kandydat_x = cel_x + math.cos(math.radians(kat)) * promien
        kandydat_y = cel_y + math.sin(math.radians(kat)) * promien
        if -ustawienia.rozmiar_swiata <= kandydat_x <= ustawienia.rozmiar_swiata and -ustawienia.rozmiar_swiata <= kandydat_y <= ustawienia.rozmiar_swiata:
            return kandydat_x, kandydat_y, kat

    # Awaryjnie wybieramy punkt po przeciwnej stronie środka świata i przycinamy go
    # do granic mapy. Taka sytuacja jest rzadka, ale zabezpiecza program.
    awaryjny_x = ogranicz_do_granic_swiata(-cel_x, ustawienia.rozmiar_swiata)
    awaryjny_y = ogranicz_do_granic_swiata(-cel_y, ustawienia.rozmiar_swiata)
    awaryjny_kat = kat_do_celu((cel_x, cel_y), (awaryjny_x, awaryjny_y))
    return awaryjny_x, awaryjny_y, awaryjny_kat


def organizacja_zaplanowanej_zasadzki_orkow(
    liczba_krokow: int,
    bohater: Bohater,
    ustawienia: UstawieniaWyprawy,
    pogoda: str,
    zasadzka: ZasadzkaOrkow,
) -> List[str]:
    """
    Uruchamia zasadzkę orków, jeśli wypada w danym kroku.

    Parametry:
    - liczba_krokow: numer aktualnego kroku,
    - bohater: bohater, którego kierunek i zasoby zostaną zmienione,
    - ustawienia: ustawienia wyprawy,
    - pogoda: aktualna pogoda,
    - zasadzka: zaplanowane zdarzenie zasadzki.

    Zasadzka odwraca ostatnio obrany kierunek o 180 stopni i rozpoczyna
    wymuszony marsz przez 4-8 kroków. Pierwszy krok ucieczki wykonywany jest
    od razu w turze zasadzki.
    """
    if zasadzka.wywolane or liczba_krokow < zasadzka.liczba_krokow:
        return []

    zasadzka.wywolane = True
    poprzedni_kat = bohater.kat
    kroki_wymuszone = random.randint(4, 8)
    bohater.kat = normalizuj_kat(bohater.kat + 180.0)
    bohater.wymuszone_kierunki_pozostale_kroki = kroki_wymuszone
    bohater.powod_wymuszonego_kierunku = "zasadzka orków"
    bohater.nazwa_celu_lokalizacji = None

    strata_zdrowia = random.randint(4, 9)
    strata_wytrzymalosci = random.randint(6, 12)
    strata_strzal = min(bohater.zasoby.strzaly, random.randint(0, 2))
    bohater.zasoby.zdrowie -= strata_zdrowia
    bohater.zasoby.wytrzymalosc -= strata_wytrzymalosci
    bohater.zasoby.strzaly -= strata_strzal

    wiadomosci = [
        "Zasadzka orków: banda orków wypada z jaru i odcina dotychczasową drogę.",
        f"Ostatni kąt {poprzedni_kat:.1f} stopni zostaje odwrócony. "
        f"Nowy wymuszony kąt ucieczki: {bohater.kat:.1f} stopni.",
        f"Ucieczka będzie trwała {kroki_wymuszone} krok/kroki. "
        f"Koszt zasadzki: zdrowie -{strata_zdrowia}, wytrzymałość -{strata_wytrzymalosci}, strzały -{strata_strzal}.",
    ]
    bohater.zasoby.zacisk()
    wiadomosci.extend(wykonaj_wymuszony_marsz(bohater, ustawienia, pogoda))
    return wiadomosci


def dodaj_zaplanowane_spotkanie_potwora(
    liczba_krokow: int,
    bohater: Bohater,
    ustawienia: UstawieniaWyprawy,
    spotkania: List[SpotkanieMitycznegoPotwora],
) -> List[str]:
    """
    Uruchamia zaplanowaną walkę z mitycznym potworem.

    Parametry:
    - liczba_krokow: numer aktualnego kroku,
    - bohater: bohater przenoszony przez potwora,
    - ustawienia: ustawienia wyprawy,
    - spotkania: lista zaplanowanych spotkań z potworami.

    Walka przenosi bohatera na punkt oddalony od celu o połowę szerokości świata
    w losowym możliwym kierunku. Po przeniesieniu kąt ustawiany jest idealnie
    w stronę celu, bo bohater wie, gdzie powinien wrócić po walce.
    """
    for spotkanie in spotkania:
        if spotkanie.wywolane or liczba_krokow < spotkanie.liczba_krokow:
            continue

        spotkanie.wywolane = True
        stara_pozycja = bohater.pozycja()
        nowy_x, nowy_y, kat_przesuniecia = wybierz_punkt_pol_swiata_od_celu(ustawienia)

        strata_zdrowia = random.randint(10, 20)
        strata_wytrzymalosci = random.randint(8, 16)
        strata_witalnosci = random.randint(5, 12)
        strata_strzal = min(bohater.zasoby.strzaly, random.randint(0, 3))

        bohater.x = nowy_x
        bohater.y = nowy_y
        bohater.kat = kat_do_celu(bohater.pozycja(), (ustawienia.cel_x, ustawienia.cel_y))
        bohater.nazwa_celu_lokalizacji = None
        bohater.wymuszone_kierunki_pozostale_kroki = 0
        bohater.powod_wymuszonego_kierunku = ""
        bohater.zasoby.zdrowie -= strata_zdrowia
        bohater.zasoby.wytrzymalosc -= strata_wytrzymalosci
        bohater.zasoby.witalnosc -= strata_witalnosci
        bohater.zasoby.strzaly -= strata_strzal
        bohater.zasoby.zacisk()

        return [
            f"Walka z mitycznym potworem: {spotkanie.imie_potwora} blokuje przejście.",
            "Potwór rozbija szyk wyprawy i przenosi bohatera daleko od celu.",
            f"Przeniesienie: z ({stara_pozycja[0]:.1f}, {stara_pozycja[1]:.1f}) "
            f"do ({bohater.x:.1f}, {bohater.y:.1f}). Punkt leży w losowym możliwym kierunku "
            f"od celu; kąt przeniesienia względem celu: {kat_przesuniecia:.1f} stopni.",
            f"Koszt walki: zdrowie -{strata_zdrowia}, wytrzymałość -{strata_wytrzymalosci}, "
            f"witalność -{strata_witalnosci}, strzały -{strata_strzal}.",
            f"Po walce bohater odzyskuje orientację. Nowy kąt w stronę celu: {bohater.kat:.1f} stopni.",
        ]

    return []


def dodaj_zaplanowane_spotkanie_elfa(
    liczba_krokow: int,
    bohater: Bohater,
    ustawienia: UstawieniaWyprawy,
    pogoda: str,
    spotkanie: SpotkanieElfow,
) -> List[str]:
    """
    Uruchamia spotkanie z leśnymi elfami w 101. kroku wyprawy.

    Parametry:
    - liczba_krokow: numer aktualnego kroku,
    - bohater: bohater, który otrzymuje nagrodę i narzucony kierunek,
    - ustawienia: ustawienia wyprawy,
    - pogoda: aktualna pogoda,
    - spotkanie: zaplanowane spotkanie elfów.

    Elfy dają po 2 eliksiry dla każdego parametru oraz 50 dukatów, ale wybierają
    random kierunek marszu na 10 kroków. Pierwszy krok narzuconej drogi wykonywany
    jest od razu w turze spotkania.
    """
    if spotkanie.wywolane or liczba_krokow < spotkanie.liczba_krokow:
        return []

    spotkanie.wywolane = True
    kat_wymuszony = random.uniform(0.0, 360.0)
    bohater.kat = normalizuj_kat(kat_wymuszony)
    bohater.wymuszone_kierunki_pozostale_kroki = 10
    bohater.powod_wymuszonego_kierunku = "kierunek narzucony przez leśne elfy"
    bohater.nazwa_celu_lokalizacji = None

    bohater.zasoby.eliksir_zycia += 2
    bohater.zasoby.eliksir_wytrzymalosci += 2
    bohater.zasoby.eliksir_witalnosci += 2
    bohater.zasoby.dukaty += 50
    bohater.zasoby.zacisk()

    wiadomosci = [
        "Spotkanie z leśnymi elfami: elfi zwiadowcy zatrzymują bohatera na ukrytej ścieżce.",
        "Elfy pomagają, ale uznają, że bezpieczna droga prowadzi inaczej niż planował bohater.",
        "Nagroda elfów: eliksir zdrowia +2, eliksir wytrzymałości +2, "
        "eliksir witalności +2, dukaty +50.",
        f"Elfy narzucają random kierunek {bohater.kat:.1f} stopni na 10 kroków.",
    ]
    wiadomosci.extend(wykonaj_wymuszony_marsz(bohater, ustawienia, pogoda))
    return wiadomosci


def zastosuj_srodek_przymusowego_ustalenia_miejsca_pobytu(
    bohater: Bohater,
    ustawienia: UstawieniaWyprawy,
    nazwa_miejsca: str,
    rodzaj_miejsca: str,
) -> List[str]:
    """
    Wykonuje akcję wymuszoną przez punkt teleportacji.

    Akcja zależy od rodzaju miejsca. Nie jest to tylko komunikat: zmienia zasoby,
    zdrowie, kierunek, a czasem także stan konia.
    """
    wiadomosci: List[str] = [f"Akcja wymuszona w punkcie teleportacji: {nazwa_miejsca}."]

    if rodzaj_miejsca == "kupiec":
        wiadomosci.append("Czar zmusza bohatera do postoju handlowego i gry o zapasy.")
        wiadomosci.extend(handel_towarowy(bohater, nazwa_miejsca))
        if bohater.zasoby.dukaty > 0 and random.random() < 0.45:
            strata = min(bohater.zasoby.dukaty, random.randint(3, 9))
            bohater.zasoby.dukaty -= strata
            wiadomosci.append(f"Zamęt po teleportacji kosztował bohatera dodatkowe dukaty -{strata}.")

    elif rodzaj_miejsca == "odpoczynek":
        bohater.zasoby.jedzenie -= 1
        bohater.zasoby.woda -= 1
        bohater.zasoby.wytrzymalosc += 7
        bohater.zasoby.witalnosc += 4
        wiadomosci.append(
            "Wymuszony krótki postój przy źródle: jedzenie -1, picie -1, "
            "wytrzymałość +7, witalność +4."
        )

    elif rodzaj_miejsca == "kon":
        wiadomosci.append("Czar wrzuca bohatera prosto na polanę dzikich koni.")
        wiadomosci.extend(sprobuj_oswoic_konia(bohater))

    elif rodzaj_miejsca == "niebezpieczenstwo":
        bohater.zasoby.zdrowie -= 14
        bohater.zasoby.woda -= 2
        bohater.zasoby.wytrzymalosc -= 10
        bohater.zasoby.witalnosc -= 4
        wiadomosci.append(
            "Wymuszona przeprawa przez niebezpieczne bagno: zdrowie -14, "
            "picie -2, wytrzymałość -10, witalność -4."
        )

    elif rodzaj_miejsca == "jedzenie":
        if random.random() < 0.65:
            jedzenie = random.randint(3, 8)
            bohater.zasoby.jedzenie += jedzenie
            bohater.zasoby.wytrzymalosc -= 3
            wiadomosci.append(f"Wymuszone zbieranie roślin: jedzenie +{jedzenie}, wytrzymałość -3.")
        else:
            bohater.zasoby.zdrowie -= 6
            bohater.zasoby.wytrzymalosc -= 3
            wiadomosci.append("Wymuszone zbieranie skończyło się źle: trujące rośliny, zdrowie -6, wytrzymałość -3.")

    elif rodzaj_miejsca == "skarb":
        dukaty = random.randint(5, 15)
        bohater.zasoby.dukaty += dukaty
        bohater.zasoby.zdrowie -= 5
        bohater.zasoby.wytrzymalosc -= 5
        wiadomosci.append(
            f"Wymuszone przeszukanie ruin: dukaty +{dukaty}, "
            "ale pułapka w ruinach zadała zdrowie -5 i wytrzymałość -5."
        )

    else:
        bohater.zasoby.wytrzymalosc -= 4
        wiadomosci.append("Nieznany punkt teleportacji kosztował bohatera czas i siły: wytrzymałość -4.")

    bohater.zasoby.zacisk()
    if bohater.kon is not None:
        bohater.kon.zacisk()
    return wiadomosci


def dodaj_zdarzenie_niepozadane(
    bohater: Bohater,
    ustawienia: UstawieniaWyprawy,
    pogoda: str,
) -> List[str]:
    """
    Dodaje niekorzystne wydarzenie zależne od poziomu trudności.

    Na łatwym poziomie takie zdarzenia są rzadkie i łagodne. Na trudnym poziomie
    występują wyraźnie częściej i mocniej uderzają w zasoby albo pozycję.
    """
    wiadomosci: List[str] = []
    trudnosc_info = USTAWIENIA_TRUDNOSCI[ustawienia.trudnosc]
    prawdopodobienstwo = float(trudnosc_info.get("prawdopodobienstwo_wystapienia_zdarzenia_niepozadanego", 0.15))

    if random.random() > prawdopodobienstwo:
        return wiadomosci

    srogosc = float(trudnosc_info["niebezpieczenstwo"])
    wydarzenie = random.choice([
        "mokre zapasy",
        "orkowy patrol",
        "osuwisko",
        "zatruta kałuża",
        "ciemna wróżba",
    ])

    if wydarzenie == "mokre zapasy":
        strata_jedzenia = min(bohater.zasoby.jedzenie, max(1, round(random.randint(1, 4) * srogosc)))
        strata_strzal = min(bohater.zasoby.strzaly, random.randint(0, 2))
        bohater.zasoby.jedzenie -= strata_jedzenia
        bohater.zasoby.strzaly -= strata_strzal
        wiadomosci.append(
            f"Niekorzystne wydarzenie zależne od trudności: wilgoć przy pogodzie '{pogoda}' "
            f"zniszczyła zapasy. Jedzenie -{strata_jedzenia}, strzały -{strata_strzal}."
        )
    elif wydarzenie == "orkowy patrol":
        if bohater.zasoby.strzaly > 0:
            bohater.zasoby.strzaly -= 1
            strata_wytrzymalosci = max(2, round(5 * srogosc))
            bohater.zasoby.wytrzymalosc -= strata_wytrzymalosci
            wiadomosci.append(
                "Niekorzystne wydarzenie zależne od trudności: orkowy patrol został odpędzony. "
                f"Strzały -1, wytrzymałość -{strata_wytrzymalosci}."
            )
        else:
            strata_zdrowia = max(8, round(13 * srogosc))
            strata_witalnosci = max(4, round(6 * srogosc))
            bohater.zasoby.zdrowie -= strata_zdrowia
            bohater.zasoby.witalnosc -= strata_witalnosci
            wiadomosci.append(
                "Niekorzystne wydarzenie zależne od trudności: orkowy patrol zaatakował, "
                f"a brak strzał pogorszył sytuację. Zdrowie -{strata_zdrowia}, witalność -{strata_witalnosci}."
            )
    elif wydarzenie == "osuwisko":
        strata_wytrzymalosci = max(4, round(8 * srogosc))
        bohater.zasoby.wytrzymalosc -= strata_wytrzymalosci
        bohater.kat = normalizuj_kat(bohater.kat + random.choice([-35, -25, 25, 35]))
        wiadomosci.append(
            "Niekorzystne wydarzenie zależne od trudności: osuwisko zepchnęło bohatera z traktu. "
            f"Wytrzymałość -{strata_wytrzymalosci}, nowy kąt {bohater.kat:.1f} stopni."
        )
    elif wydarzenie == "zatruta kałuża":
        strata_zdrowia = max(4, round(7 * srogosc))
        strata_wody = min(bohater.zasoby.woda, max(1, round(2 * srogosc)))
        bohater.zasoby.zdrowie -= strata_zdrowia
        bohater.zasoby.woda -= strata_wody
        wiadomosci.append(
            "Niekorzystne wydarzenie zależne od trudności: część wody okazała się skażona. "
            f"Zdrowie -{strata_zdrowia}, picie -{strata_wody}."
        )
    elif wydarzenie == "ciemna wróżba":
        strata_witalnosci = max(3, round(6 * srogosc))
        bohater.zasoby.witalnosc -= strata_witalnosci
        wiadomosci.append(
            "Niekorzystne wydarzenie zależne od trudności: ciemna wróżba osłabiła morale. "
            f"Witalność -{strata_witalnosci}."
        )

    bohater.zasoby.zacisk()
    if bohater.kon is not None:
        bohater.kon.zacisk()
    return wiadomosci


def wartosc_parametrow_przezywalnosci(bohater: Bohater) -> Dict[str, int]:
    """
    Zwraca trzy najważniejsze parametry przeżyciowe bohatera.
    """
    return {
        "zdrowie": bohater.zasoby.zdrowie,
        "wytrzymałość": bohater.zasoby.wytrzymalosc,
        "witalność": bohater.zasoby.witalnosc,
    }


def krytyczne_parametry_przezywalnosci(bohater: Bohater) -> Dict[str, int]:
    """
    Wskazuje parametry przeżyciowe, które spadły poniżej PROG_WYWOLANIA_AKCJI_RATUNKOWEJ.

    Ten próg uruchamia mechanizm ratunkowy. Dodatkowo, jeżeli któryś parametr
    spadnie poniżej PROG_ELIKSIRU_RATUNKOWEGO, program automatycznie próbuje
    użyć odpowiedniego eliksiru, zanim dopuści do śmierci bohatera.
    """
    return {
        nazwa: wartosc
        for nazwa, wartosc in wartosc_parametrow_przezywalnosci(bohater).items()
        if wartosc < PROG_WYWOLANIA_AKCJI_RATUNKOWEJ
    }


def ma_krytyczne_parametry_przezywalnosci(bohater: Bohater) -> bool:
    """
    Sprawdza, czy którykolwiek parametr przeżyciowy jest krytycznie niski.
    """
    return bool(krytyczne_parametry_przezywalnosci(bohater))


def opis_procesu_odzycia(ustawienia: UstawieniaWyprawy) -> str:
    """
    Dobiera opis zdarzenia ratunkowego do terenu wyprawy.

    Ten opis dotyczy lokalnej pomocy dostępnej bez specjalnego spotkania
    z postacią. Strażnik i krasnolud mają osobne, losowe szanse pojawienia się.
    """
    przez_teren = {
        "rowniny rohanu": "bohater wykorzystał osłonięty jar i zioła znalezione przy trakcie Rohirrimów",
        "lasy mirkwood": "bohater znalazł bezpieczną polanę, leczniczy mech i wodę spod korzeni drzew",
        "gory mgliste": "bohater schronił się w skalnej niszy i użył minerałów do opatrzenia ran",
        "martwe bagna": "bohater odnalazł suchy pagórek i rośliny zmniejszające zatrucie bagiennym powietrzem",
    }
    return przez_teren.get(ustawienia.typ_terenu, "bohater znalazł osłonięte miejsce i lecznicze rośliny")


def cel_odzycia_osiagniety(bohater: Bohater, celowe_imiona: set[str]) -> bool:
    """
    Sprawdza, czy wszystkie zagrożone parametry przekroczyły 50 punktów.

    W mechanizmie ratunkowym nie wystarczy już jednorazowe +20. Program wykonuje
    kolejne korzystne działania aż każdy parametr, który uruchomił ratunek,
    będzie miał więcej niż 50 punktów.
    """
    wartosci = wartosc_parametrow_przezywalnosci(bohater)
    return all(wartosci[nazwa] > 50 for nazwa in celowe_imiona)


def cel_odzycia_tekst(bohater: Bohater, celowe_imiona: set[str]) -> str:
    """
    Zwraca czytelny opis parametrów objętych ratunkiem.
    """
    wartosci = wartosc_parametrow_przezywalnosci(bohater)
    nazwy_uporzadkowane = ["zdrowie", "wytrzymałość", "witalność"]
    return ", ".join(
        f"{nazwa}={wartosci[nazwa]}"
        for nazwa in nazwy_uporzadkowane
        if nazwa in celowe_imiona
    )


def eliksir_liczony_do_parametrow(bohater: Bohater, nazwa_parametru: str) -> int:
    """
    Zwraca liczbę eliksirów przypisanych do konkretnego parametru.
    """
    if nazwa_parametru == "zdrowie":
        return bohater.zasoby.eliksir_zycia
    if nazwa_parametru == "wytrzymałość":
        return bohater.zasoby.eliksir_wytrzymalosci
    if nazwa_parametru == "witalność":
        return bohater.zasoby.eliksir_witalnosci
    return 0


def uzyj_pojedynczy_eliksir_dla_parametrow(bohater: Bohater, nazwa_parametru: str) -> Optional[str]:
    """
    Używa jednego eliksiru właściwego dla podanego parametru.

    Zwraca opis wykonanego użycia albo None, jeżeli bohater nie miał
    odpowiedniego eliksiru. Funkcja jest wspólna dla zwykłego ratunku
    oraz dla natychmiastowego ratowania życia poniżej 10 punktów.
    """
    if nazwa_parametru == "zdrowie" and bohater.zasoby.eliksir_zycia > 0:
        bohater.zasoby.eliksir_zycia -= 1
        bohater.zasoby.zdrowie += 50
        bohater.zasoby.zacisk()
        return "Eliksir zdrowia -1, zdrowie +50."

    if nazwa_parametru == "wytrzymałość" and bohater.zasoby.eliksir_wytrzymalosci > 0:
        bohater.zasoby.eliksir_wytrzymalosci -= 1
        bohater.zasoby.wytrzymalosc += 50
        bohater.zasoby.zacisk()
        return "Eliksir wytrzymałości -1, wytrzymałość +50."

    if nazwa_parametru == "witalność" and bohater.zasoby.eliksir_witalnosci > 0:
        bohater.zasoby.eliksir_witalnosci -= 1
        bohater.zasoby.witalnosc += 50
        bohater.zasoby.zacisk()
        return "Eliksir witalności -1, witalność +50."

    return None


def dodaj_eliksir_ratujacy_zycie_gdy_potrzeba(bohater: Bohater) -> List[str]:
    """
    Automatycznie używa eliksirów, gdy parametr spadnie poniżej 10 punktów.

    Parametry:
    - bohater: bohater, którego parametry i ekwipunek są sprawdzane.

    Zasada działania:
    - jeżeli zdrowie, wytrzymałość albo witalność spadnie poniżej 10,
      bohater natychmiast używa odpowiedniego eliksiru, jeśli go posiada;
    - jeżeli parametr spadł do 0, ale właściwy eliksir jest dostępny, eliksir
      nadal ratuje bohatera przed śmiercią;
    - jeżeli parametru nie da się uratować eliksirem i osiągnie 0, warunek
      końcowy zakończy wyprawę śmiercią bohatera.
    """
    wiadomosci: List[str] = []
    wartosci = wartosc_parametrow_przezywalnosci(bohater)
    nazwy_uporzadkowane = sorted(wartosci, key=lambda nazwa: wartosci[nazwa])

    for nazwa_parametru in nazwy_uporzadkowane:
        wartosc = wartosc_parametrow_przezywalnosci(bohater)[nazwa_parametru]
        if wartosc < PROG_ELIKSIRU_RATUNKOWEGO and eliksir_liczony_do_parametrow(bohater, nazwa_parametru) > 0:
            wynik = uzyj_pojedynczy_eliksir_dla_parametrow(bohater, nazwa_parametru)
            if wynik is not None:
                if wartosc <= 0:
                    powod = "parametr osiągnął 0 i groziła natychmiastowa śmierć"
                else:
                    powod = f"parametr spadł poniżej {PROG_ELIKSIRU_RATUNKOWEGO} punktów"
                wiadomosci.append(
                    f"Automatyczny ratunek eliksirem: parametr '{nazwa_parametru}' miał wartość {wartosc}, "
                    f"bo {powod}. {wynik}"
                )

    if bohater.nazwy_osob_pomoc:
        konkretne_wartosci = wartosc_parametrow_przezywalnosci(bohater)
        bohater.nazwy_osob_pomoc = {
            nazwa for nazwa in bohater.nazwy_osob_pomoc if konkretne_wartosci[nazwa] <= 50
        }

    return wiadomosci


def uzyj_ratujacego_eliksiru_gdy_dostepny(bohater: Bohater, celowe_imiona: set[str]) -> List[str]:
    """
    Używa odpowiedniego eliksiru jako pierwszej akcji ratunkowej.

    Parametry:
    - bohater: bohater, który może mieć eliksiry w ekwipunku,
    - celowe_imiona: zbiór parametrów ratowanych w danej serii ratunkowej.

    Zasada: jeżeli ratowany jest konkretny parametr i bohater ma odpowiadający
    mu eliksir, to właśnie ten eliksir jest używany przed odpoczynkiem,
    handlem, pomocą Halbarada/Balina albo akcją terenową. Użycie eliksiru
    liczy się jako jedna akcja w danym kroku.
    """
    wartosci = wartosc_parametrow_przezywalnosci(bohater)
    uporzadkowane_cele = sorted(celowe_imiona, key=lambda nazwa: wartosci[nazwa])

    for nazwa_celu in uporzadkowane_cele:
        wynik = uzyj_pojedynczy_eliksir_dla_parametrow(bohater, nazwa_celu)
        if wynik is not None:
            return [
                f"Akcja ratunkowa: użyto eliksiru dla parametru {nazwa_celu} "
                f"w pierwszej kolejności. {wynik}"
            ]

    return []


def dodaj_ratunek_przez_straznika(bohater: Bohater, celowe_imiona: set[str]) -> List[str]:
    """
    Wykonuje pojedynczą akcję ratunkową strażnika.

    Parametry:
    - bohater: bohater wyprawy,
    - celowe_imiona: parametry objęte ratunkiem.

    W trybie ratunkowym pomoc strażnika jest losowana z prawdopodobieństwem
    20%. Pierwszym imieniem w puli jest Halbarad, ale program może wybrać też
    innego niepowtórzonego strażnika, aby raport nie pokazywał ciągle tej
    samej postaci.
    """
    imie_pomocnika = wybierz_niespotkane_imie(bohater, IMIONA_RATOWNICZYCH_STRAZNIKOW, zezwol_na_globalne_rozwiazanie_awaryjne=False)
    if imie_pomocnika is None:
        imie_pomocnika = "wędrowny strażnik"

    bohater.zasoby.zdrowie += 28
    bohater.zasoby.wytrzymalosc += 24
    bohater.zasoby.witalnosc += 20
    bohater.zasoby.strzaly += 2
    bohater.zasoby.zacisk()
    return [
        f"Spotkanie ratunkowe: Strażnik {imie_pomocnika} pojawił się na szlaku. "
        "Zdrowie +28, wytrzymałość +24, witalność +20, strzały +2."
    ]


def dodaj_ratunek_przez_krasnala(bohater: Bohater, celowe_imiona: set[str]) -> List[str]:
    """
    Wykonuje pojedynczą akcję ratunkową krasnoluda.

    Parametry:
    - bohater: bohater wyprawy,
    - celowe_imiona: parametry objęte ratunkiem.

    W trybie ratunkowym pomoc krasnoluda jest losowana z prawdopodobieństwem
    20%. Pierwszym imieniem w puli jest Balin, a kolejne imiona pozwalają
    uniknąć powtarzania tej samej postaci na długiej trasie.
    """
    imie_pomocnika = wybierz_niespotkane_imie(bohater, IMIONA_RATOWNICZYCH_KRASNALI, zezwol_na_globalne_rozwiazanie_awaryjne=False)
    if imie_pomocnika is None:
        imie_pomocnika = "wędrowny krasnolud"

    bohater.zasoby.zdrowie += 18
    bohater.zasoby.wytrzymalosc += 30
    bohater.zasoby.witalnosc += 16
    bohater.zasoby.jedzenie += 5
    bohater.zasoby.woda += 4
    bohater.zasoby.zacisk()
    wymus_limit_przechowywania(bohater)
    return [
        f"Spotkanie ratunkowe: Krasnolud {imie_pomocnika} odnalazł bohatera. "
        "Zdrowie +18, wytrzymałość +30, witalność +16, jedzenie +5, picie +4."
    ]


def dodaj_wspolna_akcje_ratunkowa(bohater: Bohater, celowe_imiona: set[str]) -> List[str]:
    """
    Wykonuje jedną wspólną akcję ratunkową, gdy w tym samym kroku wylosowano
    zarówno strażnika, jak i krasnoluda.

    Parametry:
    - bohater: bohater wyprawy,
    - celowe_imiona: parametry objęte ratunkiem.

    Formalnie nadal jest to jedna akcja kroku: bohater korzysta z jednej
    wspólnej pomocy dwóch sprzymierzeńców. Imiona są wybierane z pul bez
    powtarzania wcześniej spotkanych bohaterów.
    """
    imie_straznika = wybierz_niespotkane_imie(bohater, IMIONA_RATOWNICZYCH_STRAZNIKOW, zezwol_na_globalne_rozwiazanie_awaryjne=False)
    imie_krasnala = wybierz_niespotkane_imie(bohater, IMIONA_RATOWNICZYCH_KRASNALI, zezwol_na_globalne_rozwiazanie_awaryjne=False)
    if imie_straznika is None:
        imie_straznika = "wędrowny strażnik"
    if imie_krasnala is None:
        imie_krasnala = "wędrowny krasnolud"

    bohater.zasoby.zdrowie += 32
    bohater.zasoby.wytrzymalosc += 34
    bohater.zasoby.witalnosc += 26
    bohater.zasoby.strzaly += 2
    bohater.zasoby.jedzenie += 4
    bohater.zasoby.woda += 4
    bohater.zasoby.zacisk()
    wymus_limit_przechowywania(bohater)
    return [
        f"Spotkanie ratunkowe: Strażnik {imie_straznika} i krasnolud {imie_krasnala} "
        "wspólnie pomogli bohaterowi. Zdrowie +32, wytrzymałość +34, "
        "witalność +26, strzały +2, jedzenie +4, picie +4."
    ]


def dodaj_ratunek_od_terenu(
    bohater: Bohater,
    ustawienia: UstawieniaWyprawy,
    celowe_imiona: set[str],
    ilosc_prob: int,
) -> List[str]:
    """
    Wykonuje pomoc wynikającą z terenu, czyli zawsze dostępną akcję ratunkową.

    To nie jest przypadkowy bonus fabularny. Bohater korzysta z tego, co realnie
    ma w zasięgu: osłony terenu, ziół, wody, niszy skalnej albo suchego miejsca
    na bagnach. Jest to jedna akcja ratunkowa w danym kroku.
    """
    if ustawienia.typ_terenu == "rowniny rohanu":
        bohater.zasoby.zdrowie += 8
        bohater.zasoby.wytrzymalosc += 16
        bohater.zasoby.witalnosc += 10
        deskrypcja = "krótki marsz do osłoniętego jaru i napar z polnych ziół"
    elif ustawienia.typ_terenu == "lasy mirkwood":
        bohater.zasoby.zdrowie += 12
        bohater.zasoby.wytrzymalosc += 8
        bohater.zasoby.witalnosc += 14
        deskrypcja = "leśna polana, czysta rosa i leczniczy mech z Mirkwood"
    elif ustawienia.typ_terenu == "gory mgliste":
        bohater.zasoby.zdrowie += 9
        bohater.zasoby.wytrzymalosc += 18
        bohater.zasoby.witalnosc += 8
        deskrypcja = "skalna nisza chroniąca przed wiatrem i krótki odpoczynek"
    elif ustawienia.typ_terenu == "martwe bagna":
        bohater.zasoby.zdrowie += 14
        bohater.zasoby.wytrzymalosc += 7
        bohater.zasoby.witalnosc += 14
        deskrypcja = "suchy pagórek i gorzkie zioła przeciwko bagiennemu osłabieniu"
    else:
        bohater.zasoby.zdrowie += 10
        bohater.zasoby.wytrzymalosc += 10
        bohater.zasoby.witalnosc += 10
        deskrypcja = opis_procesu_odzycia(ustawienia)

    bohater.zasoby.zacisk()
    return [
        f"Akcja ratunkowa: {deskrypcja}. "
        "To zdarzenie było dostępne z punktu widzenia bohatera i poprawiło parametry przeżyciowe."
    ]


def dodaj_najlepsza_dostepna_akcja_ratunkowa(
    bohater: Bohater,
    ustawienia: UstawieniaWyprawy,
    celowe_imiona: set[str],
    ilosc_prob: int,
) -> List[str]:
    """
    Wybiera jedną najlepszą dostępną akcję ratunkową dla najsłabszego parametru.

    Program nie losuje tu zdarzeń szkodliwych. Wybiera z akcji, które bohater może
    wykonać w danym stanie: zjeść, napić się, odpocząć, zapłacić za pomoc,
    wykorzystać konia albo skorzystać z terenu. Jeżeli po tej jednej akcji
    parametr nadal nie przekroczył 50, następny krok także będzie ratunkowy.
    """
    wartosci = wartosc_parametrow_przezywalnosci(bohater)
    najslabsze_imie = min(celowe_imiona, key=lambda nazwa: wartosci[nazwa])
    wiadomosci: List[str] = []

    if najslabsze_imie == "zdrowie" and bohater.zasoby.jedzenie > 0 and bohater.zasoby.woda > 0:
        bohater.zasoby.jedzenie -= 1
        bohater.zasoby.woda -= 1
        bohater.zasoby.zdrowie += 20
        bohater.zasoby.wytrzymalosc += 8
        bohater.zasoby.witalnosc += 8
        wiadomosci.append(
            "Akcja ratunkowa: opatrunek, posiłek i woda. "
            "Jedzenie -1, picie -1, zdrowie +20, wytrzymałość +8, witalność +8."
        )
    elif najslabsze_imie == "wytrzymałość" and bohater.zasoby.jedzenie > 0:
        bohater.zasoby.jedzenie -= 1
        bohater.zasoby.wytrzymalosc += 20
        bohater.zasoby.witalnosc += 6
        wiadomosci.append(
            "Akcja ratunkowa: szybki posiłek wzmacniający. "
            "Jedzenie -1, wytrzymałość +20, witalność +6."
        )
    elif najslabsze_imie == "witalność" and bohater.zasoby.woda > 0:
        bohater.zasoby.woda -= 1
        bohater.zasoby.witalnosc += 20
        bohater.zasoby.zdrowie += 6
        wiadomosci.append(
            "Akcja ratunkowa: nawodnienie i oddech w osłoniętym miejscu. "
            "Picie -1, witalność +20, zdrowie +6."
        )
    elif bohater.zasoby.dukaty >= 6:
        bohater.zasoby.dukaty -= 6
        bohater.zasoby.zdrowie += 14
        bohater.zasoby.wytrzymalosc += 14
        bohater.zasoby.witalnosc += 14
        wiadomosci.append(
            "Akcja ratunkowa: bohater zapłacił za szybką pomoc napotkanemu wędrowcowi. "
            "Dukaty -6, zdrowie +14, wytrzymałość +14, witalność +14."
        )
    elif bohater.kon is not None and bohater.kon.jest_zdrowy() and bohater.kon.wytrzymalosc > 8:
        bohater.kon.wytrzymalosc -= 6
        bohater.zasoby.wytrzymalosc += 14
        bohater.zasoby.witalnosc += 12
        wiadomosci.append(
            "Akcja ratunkowa: koń pomógł dotrzeć do osłoniętego miejsca. "
            "Wytrzymałość konia -6, wytrzymałość +14, witalność +12."
        )
        bohater.kon.zacisk()
    elif bohater.zasoby.strzaly > 0 and bohater.zasoby.jedzenie < limit_jedzenia_i_wody(bohater):
        bohater.zasoby.strzaly -= 1
        zdobyte_pozywienie = random.randint(5, 9)
        bohater.zasoby.jedzenie += zdobyte_pozywienie
        bohater.zasoby.wytrzymalosc += 6
        wiadomosci.append(
            f"Akcja ratunkowa: bezpieczne polowanie awaryjne. "
            f"Strzały -1, jedzenie +{zdobyte_pozywienie}, wytrzymałość +6."
        )
    else:
        wiadomosci.extend(dodaj_ratunek_od_terenu(bohater, ustawienia, celowe_imiona, ilosc_prob))

    bohater.zasoby.zacisk()
    wiadomosci.extend(wymus_limit_przechowywania(bohater))
    return wiadomosci


def akcja_ratunkowa_potrzebna(bohater: Bohater) -> bool:
    """
    Sprawdza, czy następny krok powinien być krokiem ratunkowym.

    Ratunek zaczyna się, gdy dowolny parametr spadnie poniżej 20. Potem trwa
    przez kolejne kroki, aż wszystkie parametry zapisane w nazwy_osob_pomoc
    przekroczą 50 punktów.
    """
    if bohater.nazwy_osob_pomoc and cel_odzycia_osiagniety(bohater, bohater.nazwy_osob_pomoc):
        bohater.nazwy_osob_pomoc.clear()
    return bool(bohater.nazwy_osob_pomoc or krytyczne_parametry_przezywalnosci(bohater))


def dodaj_akcje_ratunkowa_gdy_potrzebna(bohater: Bohater, ustawienia: UstawieniaWyprawy) -> List[str]:
    """
    Wykonuje jeden krok ratunkowy.

    W poprzednich wersjach program mógł wykonać kilka akcji ratunkowych w jednym
    kroku. Teraz obowiązuje zasada: jeden krok = jedna akcja. Jeżeli parametr,
    który spadł poniżej 20, nadal nie przekroczył 50, kolejny krok także będzie
    krokiem ratunkowym. Losowanie Halbarada i Balina odbywa się w każdym kroku
    ratowania parametrów.
    """
    wiadomosci: List[str] = []

    nowy_krytyczny = krytyczne_parametry_przezywalnosci(bohater)
    for nazwa in nowy_krytyczny:
        bohater.nazwy_osob_pomoc.add(nazwa)

    if not bohater.nazwy_osob_pomoc:
        return []

    # Do raportu końcowego trafia zwięzła informacja: który parametr był zbyt niski.
    if nowy_krytyczny:
        wiadomosci.append(
            "[RATUNEK PARAMETRÓW] Zbyt niski parametr: "
            + cel_odzycia_tekst(bohater, set(nowy_krytyczny.keys()))
            + "."
        )

    celowe_imiona = set(bohater.nazwy_osob_pomoc)

    wiadomosci_eliksirow = uzyj_ratujacego_eliksiru_gdy_dostepny(bohater, celowe_imiona)
    if wiadomosci_eliksirow:
        wiadomosci.extend(wiadomosci_eliksirow)
    else:
        pojawienia_straznikow = random.random() < 0.20
        pojawienia_krasnali = random.random() < 0.20

        if pojawienia_straznikow and pojawienia_krasnali:
            wiadomosci.extend(dodaj_wspolna_akcje_ratunkowa(bohater, celowe_imiona))
        elif pojawienia_straznikow:
            wiadomosci.extend(dodaj_ratunek_przez_straznika(bohater, celowe_imiona))
        elif pojawienia_krasnali:
            wiadomosci.extend(dodaj_ratunek_przez_krasnala(bohater, celowe_imiona))
        else:
            wiadomosci.extend(dodaj_najlepsza_dostepna_akcja_ratunkowa(bohater, ustawienia, celowe_imiona, ilosc_prob=1))

    # Jeżeli w trakcie ratowania inny parametr też spadł poniżej 20, zostaje
    # dopisany do listy ratowanej od następnego kroku.
    po_krytycznej_akcji = krytyczne_parametry_przezywalnosci(bohater)
    for nazwa in po_krytycznej_akcji:
        bohater.nazwy_osob_pomoc.add(nazwa)

    if bohater.nazwy_osob_pomoc and cel_odzycia_osiagniety(bohater, bohater.nazwy_osob_pomoc):
        wiadomosci.append(
            "Ratunek zakończony: parametry objęte ratunkiem przekroczyły 50 punktów."
        )
        bohater.nazwy_osob_pomoc.clear()
    else:
        wiadomosci.append(
            "Ratunek będzie kontynuowany w następnym kroku, jeśli ratowany parametr nadal nie przekracza 50 punktów."
        )

    return wiadomosci

def dodaj_losowe_zdarzenie(bohater: Bohater, ustawienia: UstawieniaWyprawy) -> List[str]:
    """
    Losuje i stosuje zdarzenie niezależne od stałych elementów świata.

    Zdarzenia nie są tylko opisem: zmieniają zasoby, położenie, kąt ruchu
    albo stan konia.
    """
    wiadomosci: List[str] = []
    wspolczynnik_niebezpieczenstwa = USTAWIENIA_TRUDNOSCI[ustawienia.trudnosc]["niebezpieczenstwo"]
    prawdopodobienstwo_zdarzenia = min(0.90, 0.52 * wspolczynnik_niebezpieczenstwa)

    if random.random() > prawdopodobienstwo_zdarzenia:
        return wiadomosci

    typ_wydarzenia = random.choice([
        "charakter",
        "zwierze",
        "plants",
        "weather_problem",
        "coins",
        "navigation",
    ])

    if typ_wydarzenia == "charakter":
        wiadomosci.extend(wydarzenie_pozytywny_bohater(bohater, ustawienia))
    elif typ_wydarzenia == "zwierze":
        wiadomosci.extend(wydarzenie_zwierze(bohater))
    elif typ_wydarzenia == "plants":
        wiadomosci.extend(wydarzenie_rosliny(bohater))
    elif typ_wydarzenia == "weather_problem":
        wiadomosci.extend(wydarzenie_problem_pogody(bohater))
    elif typ_wydarzenia == "coins":
        wiadomosci.extend(wydarzenie_pieniadze(bohater))
    elif typ_wydarzenia == "navigation":
        wiadomosci.extend(wydarzenie_nawigacja(bohater, ustawienia))

    bohater.zasoby.zacisk()
    if bohater.kon is not None:
        bohater.kon.zacisk()
    return wiadomosci



def wydarzenie_pozytywny_bohater(bohater: Bohater, ustawienia: UstawieniaWyprawy) -> List[str]:
    """
    Obsługuje losowe spotkanie z postacią ze świata Tolkiena.

    Pozytywni bohaterowie są wybierani z puli kilkunastu imion i zapisywani
    w historii spotkań, aby ta sama postać nie pojawiała się wielokrotnie
    podczas jednej wyprawy. Wrogie lub kłopotliwe spotkania, takie jak Gollum
    albo Czarny Jeździec, mogą się powtarzać, bo są traktowane jako zagrożenia,
    a nie jako pomocni bohaterowie.
    """
    wiadomosci: List[str] = []

    # Najpierw próbujemy wylosować pomocną postać. Gdy pula niepowtórzonych
    # bohaterów się wyczerpie, zdarzenie przechodzi w wariant niekorzystny.
    if random.random() < 0.72:
        charakter = wybierz_niespotkane_imie(bohater, PULA_IMION_POZYTYWNYCH_BOHATEROW)
    else:
        charakter = None

    if charakter is None:
        charakter = random.choice(["Gollum", "Czarny Jeździec"])

    if charakter == "Gandalf":
        bohater.zasoby.witalnosc += 12
        bohater.kat = kat_do_celu(bohater.pozycja(), (ustawienia.cel_x, ustawienia.cel_y))
        wiadomosci.append(
            "Spotkanie: Gandalf wskazał właściwy kierunek. Witalność +12, "
            f"kąt ustawiony na {bohater.kat:.1f} stopni."
        )
    elif charakter == "Aragorn":
        bohater.zasoby.zdrowie += 10
        bohater.zasoby.wytrzymalosc += 8
        wiadomosci.append("Spotkanie: Aragorn opatrzył rany i poprawił morale. Zdrowie +10, wytrzymałość +8.")
    elif charakter == "Legolas":
        strzaly = random.randint(2, 5)
        bohater.zasoby.strzaly += strzaly
        wiadomosci.append(f"Spotkanie: Legolas podarował lekkie strzały. Strzały +{strzaly}.")
    elif charakter == "Sam":
        jedzenie = random.randint(4, 8)
        woda = random.randint(2, 5)
        bohater.zasoby.jedzenie += jedzenie
        bohater.zasoby.woda += woda
        wiadomosci.append(f"Spotkanie: Sam podzielił się zapasami. Jedzenie +{jedzenie}, picie +{woda}.")
    elif charakter == "Frodo":
        bohater.zasoby.witalnosc += 9
        bohater.zasoby.dukaty += 4
        wiadomosci.append("Spotkanie: Frodo przypomniał bohaterowi sens misji. Witalność +9, dukaty +4.")
    elif charakter == "Faramir":
        strzaly = random.randint(1, 3)
        bohater.zasoby.strzaly += strzaly
        bohater.zasoby.zdrowie += 6
        wiadomosci.append(f"Spotkanie: Faramir udzielił pomocy zwiadowczej. Zdrowie +6, strzały +{strzaly}.")
    elif charakter == "Éomer":
        bohater.zasoby.wytrzymalosc += 11
        bohater.zasoby.strzaly += 1
        wiadomosci.append("Spotkanie: Éomer pomógł znaleźć szybszy trakt. Wytrzymałość +11, strzały +1.")
    elif charakter == "Éowina":
        bohater.zasoby.zdrowie += 8
        bohater.zasoby.witalnosc += 8
        wiadomosci.append("Spotkanie: Éowina dodała odwagi i opatrzyła drobne rany. Zdrowie +8, witalność +8.")
    elif charakter == "Elrond":
        bohater.zasoby.eliksir_zycia += 1
        bohater.zasoby.witalnosc += 6
        wiadomosci.append("Spotkanie: Elrond przekazał eliksir zdrowia i radę. Eliksir zdrowia +1, witalność +6.")
    elif charakter == "Glorfindel":
        bohater.kat = kat_do_celu(bohater.pozycja(), (ustawienia.cel_x, ustawienia.cel_y))
        bohater.zasoby.wytrzymalosc += 8
        wiadomosci.append(
            "Spotkanie: Glorfindel rozpoznał drogę bezbłędnie. "
            f"Kąt ustawiony na {bohater.kat:.1f} stopni, wytrzymałość +8."
        )
    elif charakter == "Radagast":
        jedzenie = random.randint(3, 7)
        woda = random.randint(3, 7)
        bohater.zasoby.jedzenie += jedzenie
        bohater.zasoby.woda += woda
        bohater.zasoby.eliksir_witalnosci += 1
        wiadomosci.append(
            f"Spotkanie: Radagast znalazł leśne zapasy. Jedzenie +{jedzenie}, "
            f"picie +{woda}, eliksir witalności +1."
        )
    elif charakter == "Gimli":
        bohater.zasoby.wytrzymalosc += 9
        bohater.zasoby.strzaly += 2
        wiadomosci.append("Spotkanie: Gimli pomógł naprawić ekwipunek. Wytrzymałość +9, strzały +2.")
    elif charakter == "Balin":
        bohater.zasoby.dukaty += 8
        bohater.zasoby.eliksir_wytrzymalosci += 1
        wiadomosci.append("Spotkanie: Balin podzielił się zapasem krasnoludów. Dukaty +8, eliksir wytrzymałości +1.")
    elif charakter == "Gollum":
        stracone_jedzenie = min(bohater.zasoby.jedzenie, random.randint(1, 4))
        stracone_dukaty = min(bohater.zasoby.dukaty, random.randint(2, 7))
        bohater.zasoby.jedzenie -= stracone_jedzenie
        bohater.zasoby.dukaty -= stracone_dukaty
        wiadomosci.append(f"Spotkanie: Gollum ukradł część zapasów. Jedzenie -{stracone_jedzenie}, dukaty -{stracone_dukaty}.")
    elif charakter == "Czarny Jeździec":
        if bohater.zasoby.strzaly > 0:
            bohater.zasoby.strzaly -= 1
            bohater.zasoby.zdrowie -= 7
            wiadomosci.append("Spotkanie: Czarny Jeździec! Bohater odstraszył go strzałą. Strzały -1, zdrowie -7.")
        else:
            bohater.zasoby.zdrowie -= 18
            bohater.zasoby.witalnosc -= 8
            wiadomosci.append("Spotkanie: Czarny Jeździec! Brak strzał utrudnił obronę. Zdrowie -18, witalność -8.")

    bohater.zasoby.zacisk()
    wiadomosci.extend(wymus_limit_przechowywania(bohater))
    return wiadomosci


def wydarzenie_zwierze(bohater: Bohater) -> List[str]:
    """
    Obsługuje losowe spotkanie ze zwierzęciem.

    Przyjazne zwierzęta pomagają, a groźne wymagają obrony lub kosztują zdrowie.
    """
    wiadomosci: List[str] = []
    zwierze = random.choice(["jeleń", "warg", "olbrzymi pająk", "orzeł", "łagodny lis"])

    if zwierze == "jeleń":
        if bohater.zasoby.strzaly > 0:
            bohater.zasoby.strzaly -= 1
            if random.random() < 0.72:
                jedzenie = random.randint(7, 13)
                bohater.zasoby.jedzenie += jedzenie
                wiadomosci.append(f"Zwierzę: upolowano jelenia. Strzały -1, jedzenie +{jedzenie}.")
            else:
                wiadomosci.append("Zwierzę: jeleń uciekł. Strzały -1.")
        else:
            wiadomosci.append("Zwierzę: zauważono jelenia, ale bohater nie miał strzał do polowania.")
    elif zwierze == "warg":
        if bohater.zasoby.strzaly > 0 and random.random() < 0.65:
            bohater.zasoby.strzaly -= 1
            bohater.zasoby.wytrzymalosc -= 3
            wiadomosci.append("Zwierzę: warg został odpędzony strzałą. Strzały -1, wytrzymałość -3.")
        else:
            bohater.zasoby.zdrowie -= 13
            bohater.zasoby.wytrzymalosc -= 7
            wiadomosci.append("Zwierzę: warg zaatakował z zarośli. Zdrowie -13, wytrzymałość -7.")
    elif zwierze == "olbrzymi pająk":
        bohater.zasoby.zdrowie -= 10
        bohater.zasoby.witalnosc -= 7
        if bohater.zasoby.strzaly > 0:
            bohater.zasoby.strzaly -= 1
            wiadomosci.append("Zwierzę: pająk z Mirkwood został powstrzymany, ale ukąsił bohatera. Strzały -1, zdrowie -10, witalność -7.")
        else:
            bohater.zasoby.zdrowie -= 6
            wiadomosci.append("Zwierzę: pająk z Mirkwood zaatakował, a brak strzał pogorszył sytuację. Zdrowie -16, witalność -7.")
    elif zwierze == "orzeł":
        bohater.zasoby.witalnosc += 8
        wiadomosci.append("Zwierzę: wielki orzeł wskazał bezpieczny przelot nad doliną. Witalność +8.")
    elif zwierze == "łagodny lis":
        bohater.zasoby.wytrzymalosc += 4
        wiadomosci.append("Zwierzę: łagodny lis poprowadził bohatera krótszą ścieżką. Wytrzymałość +4.")

    return wiadomosci



def wydarzenie_rosliny(bohater: Bohater) -> List[str]:
    """
    Obsługuje znalezienie roślin lub grzybów.
    """
    wiadomosci: List[str] = []
    if random.random() < 0.80:
        jedzenie = random.randint(2, 7)
        bohater.zasoby.jedzenie += jedzenie
        wiadomosci.append(f"Znalezisko: jadalne jagody i korzenie. Jedzenie +{jedzenie}.")
    else:
        bohater.zasoby.zdrowie -= 5
        wiadomosci.append("Znalezisko: trujące grzyby! Zdrowie -5.")
    return wiadomosci



def wydarzenie_problem_pogody(bohater: Bohater) -> List[str]:
    """
    Obsługuje drobny problem związany z pogodą albo drogą.
    """
    wiadomosci: List[str] = []
    problem = random.choice(["błoto", "zimny wiatr", "oberwanie chmury", "śliska ścieżka"])

    if problem == "błoto":
        bohater.zasoby.wytrzymalosc -= 6
        wiadomosci.append("Zdarzenie: błoto spowolniło marsz. Wytrzymałość -6.")
    elif problem == "zimny wiatr":
        bohater.zasoby.witalnosc -= 5
        wiadomosci.append("Zdarzenie: zimny wiatr osłabił organizm. Witalność -5.")
    elif problem == "oberwanie chmury":
        stracone_jedzenie = min(bohater.zasoby.jedzenie, random.randint(1, 3))
        bohater.zasoby.jedzenie -= stracone_jedzenie
        bohater.zasoby.wytrzymalosc -= 4
        wiadomosci.append(f"Zdarzenie: ulewa przemoczyła część zapasów. Jedzenie -{stracone_jedzenie}, wytrzymałość -4.")
    elif problem == "śliska ścieżka":
        bohater.zasoby.zdrowie -= 4
        bohater.zasoby.wytrzymalosc -= 4
        wiadomosci.append("Zdarzenie: upadek na śliskiej ścieżce. Zdrowie -4, wytrzymałość -4.")

    return wiadomosci



def wydarzenie_pieniadze(bohater: Bohater) -> List[str]:
    """
    Obsługuje znalezienie albo utratę dukatów.
    """
    wiadomosci: List[str] = []
    if random.random() < 0.70:
        dukaty = random.randint(4, 14)
        bohater.zasoby.dukaty += dukaty
        wiadomosci.append(f"Znalezisko: sakiewka przy starym trakcie. Dukaty +{dukaty}.")
    else:
        lost = min(bohater.zasoby.dukaty, random.randint(2, 8))
        bohater.zasoby.dukaty -= lost
        wiadomosci.append(f"Zdarzenie: pęknięta sakiewka. Dukaty -{lost}.")
    return wiadomosci



def wydarzenie_nawigacja(bohater: Bohater, ustawienia: UstawieniaWyprawy) -> List[str]:
    """
    Obsługuje zdarzenie nawigacyjne, które zmienia kierunek ruchu.
    """
    wiadomosci: List[str] = []
    if random.random() < 0.65:
        bohater.kat = kat_do_celu(bohater.pozycja(), (ustawienia.cel_x, ustawienia.cel_y))
        bohater.zasoby.witalnosc += 3
        wiadomosci.append(
            f"Nawigacja: znaleziono stary kamień milowy. Kąt do celu: {bohater.kat:.1f}, witalność +3."
        )
    else:
        bohater.kat = normalizuj_kat(bohater.kat + random.choice([-45, -30, 30, 45]))
        bohater.zasoby.wytrzymalosc -= 3
        wiadomosci.append(f"Nawigacja: mylący trakt zmienił kierunek marszu. Nowy kąt: {bohater.kat:.1f}, wytrzymałość -3.")
    return wiadomosci



def zastosuj_elementy_swiata(bohater: Bohater, ustawienia: UstawieniaWyprawy, elementy: List[ElementSwiata]) -> List[str]:
    """
    Sprawdza, czy bohater dotarł do któregoś elementu świata.

    Za faktyczne dojście do lokacji przyjmujemy odległość mniejszą lub równą
    3 jednostkom od środka lokacji. Sama obecność w promieniu 40 jednostek
    uruchamia tylko wybór lokacji jako tymczasowego celu, ale nie daje jeszcze
    bonusu ani efektu tej lokacji.
    """
    wiadomosci: List[str] = []
    for element in elementy:
        if element.odwiedzone:
            continue
        if odleglosc(bohater.pozycja(), element.pozycja()) <= ZASIEG_DOTARCIA_DO_LOKALIZACJI:
            element.odwiedzone = True
            if bohater.nazwa_celu_lokalizacji == element.nazwa:
                bohater.nazwa_celu_lokalizacji = None
                wiadomosci.append(
                    f"Lokacja osiągnięta: {element.nazwa}. Bohater znalazł się bliżej niż "
                    f"{ZASIEG_DOTARCIA_DO_LOKALIZACJI:g} jednostki od środka lokacji. "
                    "Po wykonaniu akcji w tym miejscu wróci do głównego celu wyprawy."
                )
            wiadomosci.extend(zastosuj_pojedynczy_element_swiata(bohater, ustawienia, element))
    return wiadomosci

def zastosuj_pojedynczy_element_swiata(bohater: Bohater, ustawienia: UstawieniaWyprawy, element: ElementSwiata) -> List[str]:
    """
    Uruchamia efekt jednego elementu świata.

    Każdy rodzaj elementu zmienia inny zasób albo stan bohatera.
    """
    wiadomosci: List[str] = []
    wiadomosci.append(f"Element świata: {element.nazwa} ({element.rodzaj}).")

    if element.rodzaj == "kupiec":
        wiadomosci.extend(handel_towarowy(bohater, element.nazwa))
    elif element.rodzaj == "odpoczynek":
        bohater.zasoby.woda += 8
        bohater.zasoby.zdrowie += 8
        bohater.zasoby.wytrzymalosc += 10
        wiadomosci.append("Odpoczynek przy źródle: picie +8, zdrowie +8, wytrzymałość +10.")
    elif element.rodzaj == "kon":
        wiadomosci.extend(sprobuj_oswoic_konia(bohater))
    elif element.rodzaj == "niebezpieczenstwo":
        bohater.zasoby.zdrowie -= 12
        bohater.zasoby.woda -= 2
        bohater.zasoby.wytrzymalosc -= 8
        wiadomosci.append("Niebezpieczne bagno wciąga buty i zapasy: zdrowie -12, picie -2, wytrzymałość -8.")
    elif element.rodzaj == "jedzenie":
        jedzenie = random.randint(7, 13)
        bohater.zasoby.jedzenie += jedzenie
        wiadomosci.append(f"Zebrano dużo jadalnych roślin. Jedzenie +{jedzenie}.")
    elif element.rodzaj == "skarb":
        dukaty = random.randint(12, 28)
        strzaly = random.randint(1, 3)
        bohater.zasoby.dukaty += dukaty
        bohater.zasoby.strzaly += strzaly
        wiadomosci.append(f"W ruinach znaleziono skrytkę: dukaty +{dukaty}, strzały +{strzaly}.")
    elif element.rodzaj == "skrot":
        rusz_w_strone_celu(bohater, ustawienia, bonusowy_dystans=8.0)
        bohater.zasoby.witalnosc += 4
        wiadomosci.append("Stary trakt skrócił drogę do celu: dodatkowy ruch w stronę celu i witalność +4.")
    elif element.rodzaj == "cel":
        wiadomosci.append("To jest obszar celu misji.")

    bohater.zasoby.zacisk()
    if bohater.kon is not None:
        bohater.kon.zacisk()
    return wiadomosci



def handel_towarowy(bohater: Bohater, nazwa_miejsca: str) -> List[str]:
    """
    Obsługuje handel albo gościnę w zdefiniowanych lokacjach.

    Chata Beorna jest wyjątkowa: bohater otrzymuje jedzenie i picie bez handlu,
    najwyżej do 50 porcji każdego zasobu. Zwykły kupiec albo gospoda losowo
    dzieli cały dostępny budżet między jedzenie, picie i strzały. Po wejściu
    do takiego miejsca bohater wydaje wszystkie dukaty, a program jasno pokazuje,
    ile przeznaczono na każdą kategorię.
    """
    wiadomosci: List[str] = []

    if "Beorna" in nazwa_miejsca:
        wiadomosci.extend(beorn_hospitalizacja(bohater))
        return wiadomosci

    if "Gospoda" in nazwa_miejsca:
        wiadomosci.extend(rzuc_kostka(bohater))

    if bohater.zasoby.dukaty <= 0:
        wiadomosci.append("Kupiec rozłożył towary, ale bohater nie ma dukatów.")
        return wiadomosci

    budzet = bohater.zasoby.dukaty
    pojemnosc = limit_jedzenia_i_wody(bohater)

    # Losowe podzielenie całego budżetu na trzy kategorie.
    # Dwa punkty cięcia tworzą trzy kwoty, których suma jest równa budżetowi.
    obetnij_a = random.randint(0, budzet)
    obetnij_b = random.randint(0, budzet)
    niski, wysoki = sorted((obetnij_a, obetnij_b))
    kategoria_budzetu = [niski, wysoki - niski, budzet - wysoki]
    random.shuffle(kategoria_budzetu)
    budzet_jedzenia, budzet_wody, budzet_strzal = kategoria_budzetu

    nagroda_jedzenie = random.randint(1, 3)
    nagroda_woda = random.randint(1, 3)
    nagroda_strzala = random.randint(4, 7)

    kupione_jedzenie = min(budzet_jedzenia // nagroda_jedzenie, max(0, pojemnosc - bohater.zasoby.jedzenie))
    kupiona_woda = min(budzet_wody // nagroda_woda, max(0, pojemnosc - bohater.zasoby.woda))
    kupione_strzaly = budzet_strzal // nagroda_strzala

    bohater.zasoby.jedzenie += kupione_jedzenie
    bohater.zasoby.woda += kupiona_woda
    bohater.zasoby.strzaly += kupione_strzaly
    bohater.zasoby.dukaty = 0

    wiadomosci.append(
        f"Handel w miejscu '{nazwa_miejsca}': cały budżet {budzet} dukatów został wydany. "
        f"Losowy podział: jedzenie {budzet_jedzenia}, picie {budzet_wody}, strzały {budzet_strzal} dukatów."
    )
    wiadomosci.append(
        f"Ceny tego dnia: jedzenie {nagroda_jedzenie} dukat/porcja, "
        f"picie {nagroda_woda} dukat/porcja, strzała {nagroda_strzala} dukatów/sztuka."
    )
    wiadomosci.append(
        f"Zakupy: jedzenie +{kupione_jedzenie}, picie +{kupiona_woda}, strzały +{kupione_strzaly}. "
        "Niewykorzystana rzeczowo reszta poszła na opłaty, naprawę bukłaków i prowizję kupca."
    )

    return wiadomosci


def beorn_hospitalizacja(bohater: Bohater) -> List[str]:
    """
    Obsługuje spotkanie w Chacie Beorna.

    Beorn nie handluje jak zwykły kupiec. Uzupełnia jedzenie i picie bohatera
    maksymalnie do 50/50, pozwala odpocząć i wzmacnia wierzchowca, jeśli bohater
    ma już konia.
    """
    wiadomosci: List[str] = []
    cel_docelowy = PODSTAWOWA_POJEMNOSC_WODY_I_JEDZENIA
    stare_jedzenie = bohater.zasoby.jedzenie
    stara_woda = bohater.zasoby.woda

    if bohater.zasoby.jedzenie < cel_docelowy:
        bohater.zasoby.jedzenie = cel_docelowy
    if bohater.zasoby.woda < cel_docelowy:
        bohater.zasoby.woda = cel_docelowy

    przyrost_jedzenia = bohater.zasoby.jedzenie - stare_jedzenie
    przyrost_wody = bohater.zasoby.woda - stara_woda
    bohater.zasoby.zdrowie += 8
    bohater.zasoby.wytrzymalosc += 12
    bohater.zasoby.witalnosc += 6

    wiadomosci.append(
        "Chata Beorna: gospodarz uzupełnił zapasy bez żądania zapłaty "
        f"do maksymalnie {cel_docelowy}/{cel_docelowy}. Jedzenie +{przyrost_jedzenia}, picie +{przyrost_wody}."
    )
    wiadomosci.append("Bezpieczny nocleg u Beorna: zdrowie +8, wytrzymałość +12, witalność +6.")

    if bohater.kon is not None:
        bohater.kon.zdrowie += 8
        bohater.kon.wytrzymalosc += 12
        bohater.kon.zacisk()
        wiadomosci.append("Beorn zadbał też o konia: zdrowie konia +8, wytrzymałość konia +12.")

    bohater.zasoby.zacisk()
    return wiadomosci

def rzuc_kostka(bohater: Bohater) -> List[str]:
    """
    Obsługuje prostą grę w kości w gospodzie.

    Bohater może wygrać albo stracić kilka dukatów.
    """
    wiadomosci: List[str] = []
    if bohater.zasoby.dukaty <= 0:
        return wiadomosci

    stawka = min(5, bohater.zasoby.dukaty)
    if random.random() < 0.50:
        wygrana = stawka * 2
        bohater.zasoby.dukaty += wygrana
        wiadomosci.append(f"Gra w kości w gospodzie: wygrana {wygrana} dukatów.")
    else:
        bohater.zasoby.dukaty -= stawka
        wiadomosci.append(f"Gra w kości w gospodzie: przegrana {stawka} dukatów.")
    return wiadomosci



def sprobuj_oswoic_konia(bohater: Bohater, szansa_sukcesu: float = 0.50) -> List[str]:
    """
    Próbuje oswoić konia z podanym prawdopodobieństwem sukcesu.

    Domyślnie szansa wynosi 50%, gdy bohater trafia na zwykłą polanę koni.
    Zaplanowane spotkania w długiej podróży mogą mieć inne wartości, np.
    30%, 60% albo 85%. W przypadku sukcesu koń zwiększa limit przenoszenia
    jedzenia i picia do 100 porcji, a jego premia prędkości wynosi 50-80%.
    """
    wiadomosci: List[str] = []

    if bohater.kon is not None:
        wiadomosci.append("Bohater ma już konia, więc tylko omija polanę.")
        return wiadomosci

    if random.random() < szansa_sukcesu:
        imiona_koni = ["Arod", "Cienistogrzywy", "Srebrny Krok", "Rohir", "Blysk"]
        kon = Kon(
            nazwa=random.choice(imiona_koni),
            zdrowie=random.randint(70, 100),
            wytrzymalosc=random.randint(65, 100),
            predkosc_bonusowa=random.uniform(0.50, 0.80),
        )
        bohater.kon = kon
        wiadomosci.append(
            f"Udało się oswoić konia: {kon.nazwa}. "
            f"Zdrowie konia {kon.zdrowie}, wytrzymałość konia {kon.wytrzymalosc}, "
            f"premia prędkości {int(kon.predkosc_bonusowa * 100)}%."
        )
        wiadomosci.append(
            f"Koń niesie juki: limit jedzenia i picia wzrósł do {KON_POJEMNOSC_WODY_I_JEDZENIA} / "
            f"{KON_POJEMNOSC_WODY_I_JEDZENIA}."
        )
    else:
        bohater.zasoby.wytrzymalosc -= 10
        bohater.zasoby.zdrowie -= 4
        wiadomosci.append("Próba oswojenia konia nie powiodła się: zdrowie -4, wytrzymałość -10.")

    return wiadomosci



def rusz_w_strone_celu(bohater: Bohater, ustawienia: UstawieniaWyprawy, bonusowy_dystans: float) -> None:
    """
    Przesuwa bohatera o dodatkowy odcinek w stronę celu.

    Funkcja jest używana np. po znalezieniu skrótu. Jeżeli bohater jest bardzo
    blisko celu, dodatkowy ruch nie może być dłuższy niż pozostała odległość.
    """
    cel = (ustawienia.cel_x, ustawienia.cel_y)
    pozostaly_dystans = odleglosc(bohater.pozycja(), cel)
    if pozostaly_dystans <= 20.0 and bonusowy_dystans > pozostaly_dystans:
        bonusowy_dystans = pozostaly_dystans

    docelowy_kat = kat_do_celu(bohater.pozycja(), cel)
    bohater.x, bohater.y = przesun_punkt(bohater.x, bohater.y, docelowy_kat, bonusowy_dystans)
    bohater.x = ogranicz_do_granic_swiata(bohater.x, ustawienia.rozmiar_swiata)
    bohater.y = ogranicz_do_granic_swiata(bohater.y, ustawienia.rozmiar_swiata)


# -----------------------------------------------------------------------------
# Turtle - prosta wizualizacja trasy
# -----------------------------------------------------------------------------


def konfiguruj_turtle(ustawienia: UstawieniaWyprawy, bohater: Bohater, elementy: List[ElementSwiata]) -> Optional[WidokTurtle]:
    """
    Przygotowuje okno turtle i rysuje granice świata oraz ważne punkty.

    Jeśli środowisko nie pozwala otworzyć okna graficznego, funkcja zwraca None,
    a program nadal działa w terminalu.
    """
    if not ustawienia.uzyj_turtle:
        return None

    try:
        # Po zamknięciu okna turtle poprzedniej wyprawy moduł turtle może
        # wewnętrznie ustawić flagę zakończenia działania. Jej ponowne ustawienie
        # pozwala bezpiecznie narysować trasę następnej wyprawy w tej samej sesji.
        try:
            turtle.TurtleScreen._RUNNING = True
        except AttributeError:
            pass

        ekran = turtle.Screen()
        ekran.clearscreen()
        ekran.title("Trasa wyprawy Zwiadowcy")
        margines = ustawienia.rozmiar_swiata * 0.12 + 10
        ekran.setworldcoordinates(
            -ustawienia.rozmiar_swiata - margines,
            -ustawienia.rozmiar_swiata - margines,
            ustawienia.rozmiar_swiata + margines,
            ustawienia.rozmiar_swiata + margines,
        )
        ekran.tracer(0)

        pisak_do_rysowanie_linii = turtle.Turtle(visible=False)
        pisak_do_rysowanie_linii.speed(0)
        pisak_do_rysowanie_linii.pensize(2)
        narysuj_granice_swiata(pisak_do_rysowanie_linii, ustawienia.rozmiar_swiata)
        narysuj_osie(pisak_do_rysowanie_linii, ustawienia.rozmiar_swiata)

        pisak_etykiet = turtle.Turtle(visible=False)
        pisak_etykiet.speed(0)
        narysuj_punkty_swiata(pisak_etykiet, bohater, ustawienia, elementy)

        pisak_sciezek = turtle.Turtle()
        pisak_sciezek.shape("turtle")
        pisak_sciezek.speed(0)
        pisak_sciezek.pensize(2)
        pisak_sciezek.penup()
        pisak_sciezek.goto(bohater.x, bohater.y)
        pisak_sciezek.pendown()

        ekran.update()
        return WidokTurtle(ekran=ekran, pisak_sciezek=pisak_sciezek, pisak_etykiet=pisak_etykiet)
    except turtle.Terminator:
        print("Okno turtle zostało zamknięte. Program będzie działał tylko w terminalu.")
        return None
    except Exception as blad:
        print(f"Nie udało się uruchomić turtle: {blad}")
        print("Program będzie działał tylko w terminalu.")
        return None



def narysuj_granice_swiata(pisak: turtle.Turtle, rozmiar_swiata: int) -> None:
    """
    Rysuje kwadratowe granice świata.
    """
    pisak.penup()
    pisak.goto(-rozmiar_swiata, -rozmiar_swiata)
    pisak.pendown()
    for _ in range(4):
        pisak.forward(rozmiar_swiata * 2)
        pisak.left(90)
    pisak.penup()



def narysuj_osie(pisak: turtle.Turtle, rozmiar_swiata: int) -> None:
    """
    Rysuje osie x i y, aby łatwiej zrozumieć położenie bohatera.
    """
    pisak.penup()
    pisak.goto(-rozmiar_swiata, 0)
    pisak.pendown()
    pisak.goto(rozmiar_swiata, 0)
    pisak.penup()
    pisak.goto(0, -rozmiar_swiata)
    pisak.pendown()
    pisak.goto(0, rozmiar_swiata)
    pisak.penup()



def narysuj_punkty_swiata(
    pisak: turtle.Turtle,
    bohater: Bohater,
    ustawienia: UstawieniaWyprawy,
    elementy: List[ElementSwiata],
) -> None:
    """
    Rysuje punkt startowy, cel i najważniejsze elementy świata.

    Turtle jest tylko prostą mapą. Wszystkie ważne informacje są nadal wypisywane
    w terminalu.
    """
    narysuj_kropke_z_etykieta(pisak, bohater.x, bohater.y, "START", "green")
    narysuj_kropke_z_etykieta(pisak, ustawienia.cel_x, ustawienia.cel_y, "CEL", "red")

    for element in elementy:
        if element.rodzaj == "cel":
            continue
        kolor = {
            "kupiec": "brown",
            "odpoczynek": "blue",
            "kon": "orange",
            "niebezpieczenstwo": "black",
            "jedzenie": "darkgreen",
            "skarb": "gold",
            "skrot": "purple",
        }.get(element.rodzaj, "gray")
        etykieta = element.nazwa.split()[0]
        narysuj_kropke_z_etykieta(pisak, element.x, element.y, etykieta, kolor)



def narysuj_kropke_z_etykieta(pisak: turtle.Turtle, x: float, y: float, etykieta: str, kolor: str) -> None:
    """
    Rysuje pojedynczy punkt z etykietą w oknie turtle.
    """
    pisak.penup()
    pisak.goto(x, y)
    pisak.dot(8, kolor)
    pisak.goto(x + 2, y + 2)
    pisak.write(etykieta, font=("Arial", 8, "normal"))
    pisak.penup()



def aktualizacja_sciezki_turtle(podglad: Optional[WidokTurtle], bohater: Bohater) -> None:
    """
    Dorysowuje kolejny odcinek trasy do aktualnej pozycji bohatera.
    """
    if podglad is None:
        return

    try:
        podglad.pisak_sciezek.goto(bohater.x, bohater.y)
        podglad.ekran.update()
    except turtle.Terminator:
        # Użytkownik mógł zamknąć okno w trakcie działania programu.
        pass



def zaznacz_punkt_koniec_turtle(podglad: Optional[WidokTurtle], bohater: Bohater) -> None:
    """
    Zaznacza punkt końcowy wyprawy w turtle.
    """
    if podglad is None:
        return

    try:
        podglad.pisak_sciezek.penup()
        podglad.pisak_sciezek.goto(bohater.x, bohater.y)
        podglad.pisak_sciezek.dot(10, "red")
        podglad.pisak_sciezek.write("KONIEC", font=("Arial", 9, "bold"))
        podglad.ekran.update()
    except turtle.Terminator:
        pass



def zobacz_rysunek_zamknij_turtle(podglad: Optional[WidokTurtle]) -> None:
    """
    Pozwala użytkownikowi obejrzeć rysunek przed zamknięciem okna turtle.

    Po zamknięciu okna przywracana jest flaga _RUNNING modułu turtle. To usuwa
    problem, w którym następna wyprawa działała w terminalu, ale trasa nie była
    rysowana po ponownym starcie symulacji.
    """
    if podglad is None:
        return

    print("\nOkno turtle pokazuje trasę wyprawy.")
    print("Kliknij w oknie turtle, aby je zamknąć i przejść dalej.")
    try:
        podglad.ekran.exitonclick()
    except turtle.Terminator:
        pass
    except Exception:
        pass
    finally:
        try:
            turtle.TurtleScreen._RUNNING = True
        except AttributeError:
            pass


# -----------------------------------------------------------------------------
# Raportowanie w terminalu
# -----------------------------------------------------------------------------


def formatowanie_zasobow(zasoby: Dict[str, int]) -> str:
    """
    Zamienia słownik zasobów na czytelny tekst w jednej linii.
    """
    return ", ".join(f"{nazwa}={wartosc}" for nazwa, wartosc in zasoby.items())


def drukuj_zasady_punktacji() -> None:
    """
    Wyświetla zasady punktacji przed startem wyprawy.

    Punktacja jest później liczona po każdym kroku i powiązana z tym, co
    faktycznie wydarzyło się w danej turze. Dzięki temu użytkownik widzi,
    dlaczego wynik rośnie albo maleje.
    """
    print("ZASADY PUNKTACJI")
    print("  Ruch:")
    print("    + około 2 pkt za każdą jednostkę zbliżenia się do celu")
    print("    - około 2 pkt za każdą jednostkę oddalenia się od celu")
    print("  Zasoby:")
    print("    +2/-2 pkt za każdą porcję jedzenia lub picia")
    print("    +3/-3 pkt za każdą strzałę")
    print("    +1/-1 pkt za każdy dukat")
    print("  Parametry życiowe:")
    print("    +3 pkt za każdy odzyskany punkt zdrowia, wytrzymałości lub witalności")
    print("    -4 pkt za każdy utracony punkt zdrowia, wytrzymałości lub witalności")
    print("  Zdarzenia:")
    print("    +40 pkt za pozytywne spotkanie z bohaterem związanym z misją i terenem")
    print("    +20 pkt za dużą próbę ratowania parametrów życiowych")
    print("       W ratunku strażnik Halbarad ma 20% szansy pojawienia się, a krasnolud Balin kolejne 20%.")
    print("    +10 do +12 pkt za korzystne spotkania ze zwierzętami lub pomoc bohaterów")
    print("    eliksiry są przechowywane w ekwipunku i używane automatycznie w pierwszej kolejności przy ratowaniu konkretnego parametru")
    print("    +35 pkt za spotkanie z leśnymi elfami, ale kierunek ruchu zostaje wtedy narzucony na 10 kroków")
    print("    -35 pkt za nieprzychylnego czarodzieja i teleportację")
    print("    -25 pkt za zasadzkę orków i wymuszony odwrót")
    print("    -45 pkt za walkę z mitycznym potworem i przeniesienie daleko od celu")
    print("    -10 do -25 pkt za groźne zwierzęta, kradzieże i dodatkowe trudności")
    print("  Koniec wyprawy:")
    print("    +600 pkt za sukces, +220 pkt za częściowy sukces")
    print("    -150 pkt za porażkę oraz dodatkowa kara za pozostałą odległość od celu")
    print()


def liczba_ze_znakiem(wartosc: int) -> str:
    """
    Zwraca liczbę z jawnym znakiem plus albo minus.
    """
    if wartosc >= 0:
        return f"+{wartosc}"
    return str(wartosc)


def dodaj_zmiane_oceny_zasobu(
    detale: List[str],
    nazwa_zasobu: str,
    zmiana: int,
    przybranie_na_wadze: int,
    strata_na_wadze: int,
) -> int:
    """
    Przelicza zmianę jednego zasobu na zmianę punktów.

    przybranie_na_wadze mówi, ile punktów daje jedna zdobyta jednostka.
    strata_na_wadze mówi, ile punktów kosztuje jedna utracona jednostka.
    """
    if zmiana == 0:
        return 0

    if zmiana > 0:
        punkty = zmiana * przybranie_na_wadze
        detale.append(f"{nazwa_zasobu}: zmiana {liczba_ze_znakiem(zmiana)} daje {liczba_ze_znakiem(punkty)} pkt")
        return punkty

    punkty = zmiana * strata_na_wadze
    detale.append(f"{nazwa_zasobu}: zmiana {liczba_ze_znakiem(zmiana)} daje {liczba_ze_znakiem(punkty)} pkt")
    return punkty


def mnozniki_wynikow_wydarzen(wydarzenia: List[str]) -> Tuple[int, List[str]]:
    """
    Dodaje punkty za charakter zdarzeń, nie tylko za same zmiany zasobów.

    Na przykład teleportacja czarodzieja jest karą także wtedy, gdy punkt
    docelowy dał później jakiś drobny zysk. Z kolei pozytywne spotkanie
    z bohaterem dostaje dodatkowy bonus fabularny.
    """
    punkty = 0
    detale: List[str] = []

    kara_czarodzieja_dodana = False
    ratownicze_bonusy_dodane = False
    pozytywne_bonusy_dodane = False
    kara_orkow_dodana = False
    kara_potwora_dodana = False
    elfickie_bonusy_dodane = False

    for wydarzenie in wydarzenia:
        lower = wydarzenie.lower()

        if "pozytywne spotkanie" in lower and not pozytywne_bonusy_dodane:
            punkty += 40
            detale.append("zdarzenie: pozytywne spotkanie z bohaterem daje +40 pkt")
            pozytywne_bonusy_dodane = True

        if wydarzenie.startswith("Spotkanie:"):
            if any(nazwa in wydarzenie for nazwa in PULA_IMION_POZYTYWNYCH_BOHATEROW + IMIONA_RATOWNICZYCH_STRAZNIKOW + IMIONA_RATOWNICZYCH_KRASNALI):
                punkty += 12
                detale.append("zdarzenie: pomoc przyjaznego bohatera daje +12 pkt")
            elif "Gollum" in wydarzenie:
                punkty -= 15
                detale.append("zdarzenie: kradzież Golluma kosztuje -15 pkt")
            elif "Czarny Jeździec" in wydarzenie:
                punkty -= 25
                detale.append("zdarzenie: spotkanie z Czarnym Jeźdźcem kosztuje -25 pkt")

        if wydarzenie.startswith("Zwierzę:"):
            if any(word in lower for word in ["upolowano", "orzeł", "łagodny lis"]):
                punkty += 10
                detale.append("zdarzenie: korzystne spotkanie ze zwierzęciem daje +10 pkt")
            elif any(word in lower for word in ["zaatak", "ukąsi", "warg", "pająk"]):
                punkty -= 12
                detale.append("zdarzenie: groźne zwierzę kosztuje -12 pkt")

        if ("czarodziej" in lower or "teleport" in lower) and not kara_czarodzieja_dodana:
            punkty -= 35
            detale.append("zdarzenie: nieprzychylny czarodziej i teleportacja kosztują -35 pkt")
            kara_czarodzieja_dodana = True

        if ("zdarzenie ratunkowe" in lower or "ratunek parametrów" in lower) and not ratownicze_bonusy_dodane:
            punkty += 20
            detale.append("zdarzenie: duża próba ratowania parametrów życiowych daje +20 pkt")
            ratownicze_bonusy_dodane = True

        if "spotkanie z leśnymi elfami" in lower and not elfickie_bonusy_dodane:
            punkty += 35
            detale.append("zdarzenie: leśne elfy dają duży bonus fabularny +35 pkt")
            elfickie_bonusy_dodane = True

        if wydarzenie.startswith("Zasadzka orków:") and not kara_orkow_dodana:
            punkty -= 25
            detale.append("zdarzenie: zasadzka orków i wymuszony odwrót kosztują -25 pkt")
            kara_orkow_dodana = True

        if wydarzenie.startswith("Walka z mitycznym potworem:") and not kara_potwora_dodana:
            punkty -= 45
            detale.append("zdarzenie: walka z mitycznym potworem kosztuje -45 pkt")
            kara_potwora_dodana = True

        if "niekorzystne wydarzenie zależne od trudności" in lower:
            punkty -= 10
            detale.append("zdarzenie: dodatkowa trudność wyprawy kosztuje -10 pkt")

    return punkty, detale


def policz_delte_wynik_krokow(rekord: RekordKroku, ustawienia: UstawieniaWyprawy) -> Tuple[int, List[str]]:
    """
    Oblicza zmianę punktów w jednym kroku.

    Punkty są powiązane z przebiegiem kroku: ruchem względem celu, zmianą
    zasobów i rodzajem zdarzeń. Funkcja zwraca zmianę punktów oraz opis,
    który jest drukowany w raporcie kroku.
    """
    detale: List[str] = []
    delta = 0

    cel = (ustawienia.cel_x, ustawienia.cel_y)
    dystans_przed = odleglosc(rekord.pozycja_przed, cel)
    dystans_po = odleglosc(rekord.pozycja_po, cel)
    progres = dystans_przed - dystans_po

    punkty_progresu = int(round(progres * 2))
    if punkty_progresu != 0:
        delta += punkty_progresu
        if progres > 0:
            detale.append(
                f"ruch: bohater zbliżył się do celu o {progres:.2f} jednostki, "
                f"czyli {liczba_ze_znakiem(punkty_progresu)} pkt"
            )
        else:
            detale.append(
                f"ruch: bohater oddalił się od celu o {abs(progres):.2f} jednostki, "
                f"czyli {liczba_ze_znakiem(punkty_progresu)} pkt"
            )

    wagi = {
        "jedzenie": (2, 2),
        "picie": (2, 2),
        "strzaly": (3, 3),
        "dukaty": (1, 1),
        "zdrowie": (3, 4),
        "wytrzymalosc": (3, 4),
        "witalnosc": (3, 4),
    }

    for nazwa_zasobu, (przybranie_na_wadze, strata_na_wadze) in wagi.items():
        przed_wartosc = rekord.zasoby_przed.get(nazwa_zasobu, 0)
        po_wartosc = rekord.zasoby_po.get(nazwa_zasobu, 0)
        zmiana = po_wartosc - przed_wartosc
        delta += dodaj_zmiane_oceny_zasobu(
            detale,
            nazwa_zasobu,
            zmiana,
            przybranie_na_wadze,
            strata_na_wadze,
        )

    wydarzenie_punkty, wydarzenie_detale = mnozniki_wynikow_wydarzen(rekord.wydarzenia)
    delta += wydarzenie_punkty
    detale.extend(wydarzenie_detale)

    if not detale:
        detale.append("brak istotnej zmiany punktów w tym kroku")

    return delta, detale


def koncowy_wynik_kalkulacji(
    bohater: Bohater,
    ustawienia: UstawieniaWyprawy,
    rekordy: List[RekordKroku],
    wynik: str,
) -> Tuple[int, List[str]]:
    """
    Oblicza końcową korektę punktów po zakończeniu wyprawy.
    """
    kalkulacja = 0
    detale: List[str] = []

    if wynik.startswith("SUKCES"):
        kalkulacja += 600
        detale.append("bonus końcowy za osiągnięcie celu: +600 pkt")
    elif wynik.startswith("CZĘŚCIOWY"):
        kalkulacja += 220
        detale.append("bonus końcowy za częściowy sukces: +220 pkt")
    else:
        kalkulacja -= 150
        detale.append("kara końcowa za porażkę: -150 pkt")

    celowy_dystans = odleglosc(bohater.pozycja(), (ustawienia.cel_x, ustawienia.cel_y))
    kara_dystans = int(celowy_dystans * 2)
    if kara_dystans > 0:
        kalkulacja -= kara_dystans
        detale.append(f"kara za pozostałą odległość od celu ({celowy_dystans:.2f}): -{kara_dystans} pkt")

    kroki_kara = len(rekordy) // 2
    if kroki_kara > 0:
        kalkulacja -= kroki_kara
        detale.append(f"mała kara za długość wyprawy ({len(rekordy)} kroków): -{kroki_kara} pkt")

    wspolczynnik_trudnosci = USTAWIENIA_TRUDNOSCI[ustawienia.trudnosc]["wspolczynnik_punktacji"]
    if wspolczynnik_trudnosci > 1.0:
        przed = kalkulacja
        kalkulacja = int(round(kalkulacja * wspolczynnik_trudnosci))
        detale.append(
            f"mnożnik trudności '{ustawienia.trudnosc}' zmienił korektę końcową "
            f"z {przed} na {kalkulacja} pkt"
        )

    return kalkulacja, detale


def drukuj_zapis_operacji(rekord: RekordKroku, bohater: Bohater) -> None:
    """
    Wypisuje w terminalu raport jednego kroku symulacji.
    """
    print("\n" + "-" * 78)
    print(f"KROK {rekord.liczba_krokow}")
    print("-" * 78)
    print(f"Akcja: {rekord.akcja}")
    print(
        "Pozycja: "
        f"({rekord.pozycja_przed[0]:.1f}, {rekord.pozycja_przed[1]:.1f}) "
        f"-> ({rekord.pozycja_po[0]:.1f}, {rekord.pozycja_po[1]:.1f})"
    )
    print(f"Zasoby przed: {formatowanie_zasobow(rekord.zasoby_przed)}")
    print(f"Zasoby po:    {formatowanie_zasobow(rekord.zasoby_po)}")
    print(
        "Punkty: "
        f"{rekord.wynik_przed} -> {rekord.wynik_po} "
        f"({liczba_ze_znakiem(rekord.wynik_delta)} pkt w tym kroku)"
    )
    print("Za co zmieniły się punkty:")
    for detal in rekord.wynik_szczegoly:
        print(f"  * {detal}")

    if bohater.kon is not None:
        print(f"Koń: {bohater.kon.nazwa}, {formatowanie_zasobow(bohater.kon.kopia())}")

    if rekord.wydarzenia:
        print("Zdarzenia i skutki:")
        for wydarzenie in rekord.wydarzenia:
            print(f"  - {wydarzenie}")
    else:
        print("Zdarzenia i skutki: brak dodatkowych zdarzeń w tym kroku.")

    print(f"Wyjaśnienie: {rekord.wyjasnienie}")



def zbuduj_wynikowa_diagnoza(bohater: Bohater, ustawienia: UstawieniaWyprawy, powod: str) -> str:
    """
    Wyjaśnia wprost, dlaczego wyprawa zakończyła się sukcesem albo porażką.

    W przypadku braku sukcesu funkcja wskazuje parametr, który najbardziej
    odpowiadał za problem: zdrowie, wytrzymałość, witalność, limit kroków
    albo odległość od celu.
    """
    celowy_dystans = odleglosc(bohater.pozycja(), (ustawienia.cel_x, ustawienia.cel_y))

    if celowy_dystans < ODLEGLOSC_DO_CELU:
        return "Bohater odniósł sukces, ponieważ znalazł się w odległości mniejszej niż 3 jednostki od celu."

    wartosci_przezycia = wartosc_parametrow_przezywalnosci(bohater)
    nieprawidlowe_parametry = [
        f"{nazwa}={wartosc}"
        for nazwa, wartosc in wartosci_przezycia.items()
        if wartosc <= 0
    ]

    if nieprawidlowe_parametry:
        return (
            "Bohater nie odniósł sukcesu, ponieważ nie mógł dalej kontynuować wyprawy. "
            "Bezpośrednio odpowiadał za to parametr: " + ", ".join(nieprawidlowe_parametry) + "."
        )

    najslabsze_imie, najslabsza_wartosc = min(wartosci_przezycia.items(), key=lambda item: item[1])

    if "limit" in powod.lower():
        return (
            "Bohater nie odniósł pełnego sukcesu, ponieważ skończył się limit kroków. "
            f"Do celu pozostało {celowy_dystans:.2f} jednostki. "
            f"Najsłabszym parametrem przeżyciowym na końcu była/jest: {najslabsze_imie}={najslabsza_wartosc}."
        )

    if "techniczny" in powod.lower():
        return (
            "Bohater nie odniósł pełnego sukcesu, ponieważ program zatrzymał tryb 'aż do skutku' "
            "na technicznym limicie bezpieczeństwa. "
            f"Do celu pozostało {celowy_dystans:.2f} jednostki, a najsłabszy parametr to {najslabsze_imie}={najslabsza_wartosc}."
        )

    if bohater.zasoby.jedzenie <= 0 or bohater.zasoby.woda <= 0:
        brakuje = []
        if bohater.zasoby.jedzenie <= 0:
            brakuje.append("jedzenie=0")
        if bohater.zasoby.woda <= 0:
            brakuje.append("picie=0")
        return (
            "Bohater nie odniósł sukcesu, ponieważ cel nie został osiągnięty, "
            "a końcowy stan zapasów był krytyczny: " + ", ".join(brakuje) + ". "
            f"Najsłabszy parametr przeżyciowy: {najslabsze_imie}={najslabsza_wartosc}."
        )

    return (
        "Bohater nie odniósł pełnego sukcesu, ponieważ nie znalazł się w obszarze celu. "
        f"Do celu pozostało {celowy_dystans:.2f} jednostki. "
        f"Najbardziej ograniczał go parametr: {najslabsze_imie}={najslabsza_wartosc}."
    )


def drukuj_koncowy_raport(
    ustawienia: UstawieniaWyprawy,
    bohater: Bohater,
    rekordy: List[RekordKroku],
    poczatkowe_zasoby: Dict[str, int],
    powod: str,
    wynik: str,
    rezultat: int,
) -> None:
    """
    Wyświetla końcowy raport wyprawy.

    Raport jest jednolity: najważniejsze zdarzenia, spotkania z bohaterami,
    zwierzętami i większe próby ratowania parametrów życiowych są wypisane
    razem w kolejności występowania, bez dzielenia ich na osobne sekcje.
    """
    print("\n" + "=" * 78)
    print("RAPORT KOŃCOWY WYPRAWY")
    print("=" * 78)
    print(f"Nazwa wyprawy: {ustawienia.nazwa_ekspedycji}")
    print(f"Bohater: {bohater.nazwa}")
    print(f"Misja: {ustawienia.typ_misji}")
    print(f"Teren: {ustawienia.typ_terenu}")
    print(f"Poziom trudności: {ustawienia.trudnosc}")
    print(f"Początkowe zasoby: {formatowanie_zasobow(poczatkowe_zasoby)}")
    print(f"Końcowa pozycja: {bohater.pozycja_tekst()}")
    print(f"Cel wyprawy: ({ustawienia.cel_x:.1f}, {ustawienia.cel_y:.1f})")
    print(f"Odległość od celu: {odleglosc(bohater.pozycja(), (ustawienia.cel_x, ustawienia.cel_y)):.2f}")
    print(f"Liczba wykonanych kroków: {len(rekordy)}")
    print(f"Pozostałe zasoby: {formatowanie_zasobow(bohater.zasoby.kopia())}")
    print(f"Końcowy limit przenoszenia jedzenia i picia: {limit_jedzenia_i_wody(bohater)} / {limit_jedzenia_i_wody(bohater)}")

    if bohater.kon is not None:
        print(f"Koń na końcu wyprawy: {bohater.kon.nazwa}, {formatowanie_zasobow(bohater.kon.kopia())}")
    else:
        print("Koń na końcu wyprawy: brak")

    wydarzenia_chronologiczne = zbierz_chronologicznie_raport_koncowy(rekordy)
    print("Przebieg ważnych zdarzeń, spotkań i prób ratowania parametrów - po kolei:")
    if wydarzenia_chronologiczne:
        for wydarzenie in wydarzenia_chronologiczne:
            print(f"  - {wydarzenie}")
    else:
        print("  - Brak dużych zdarzeń. Wyprawa była wyjątkowo spokojna.")

    rezultat_krokow = rekordy[-1].wynik_po if rekordy else 0
    koncowa_regulacja, koncowa_regulacja_szczegolow = koncowy_wynik_kalkulacji(bohater, ustawienia, rekordy, wynik)

    print(f"Przyczyna zakończenia: {powod}")
    print(f"Wyjaśnienie wyniku: {zbuduj_wynikowa_diagnoza(bohater, ustawienia, powod)}")
    print(f"Końcowy wynik wyprawy: {wynik}")
    print(f"Punktacja z kroków: {rezultat_krokow}")
    print("Końcowa korekta punktów:")
    for detal in koncowa_regulacja_szczegolow:
        print(f"  - {detal}")
    print(f"Suma korekty końcowej: {liczba_ze_znakiem(koncowa_regulacja)} pkt")
    print(f"Wynik punktowy: {rezultat}")
    print("=" * 78 + "\n")


def zbierz_chronologicznie_raport_koncowy(rekordy: List[RekordKroku]) -> List[str]:
    """
    Zbiera ważne wydarzenia do jednolitego raportu końcowego.

    Funkcja nie dzieli raportu na osobne sekcje. Zamiast tego przechodzi po
    krokach wyprawy i dopisuje spotkania z postaciami, spotkania ze zwierzętami,
    próby zdobycia konia, odwiedzone lokacje, handel, czarodziejów oraz duże
    próby ratowania parametrów życiowych dokładnie w kolejności wystąpienia.
    """
    wydarzenia_w_raporcie: List[str] = []
    zobaczone: set[Tuple[int, str]] = set()

    wazne_znaczniki = [
        "Spotkanie",
        "Element świata",
        "oswoić",
        "oswojenia",
        "Handel",
        "Chata Beorna",
        "Gra w kości",
        "Okazja na konia",
        "Zwierzę",
        "Znalezisko",
        "Niebezpieczne",
        "Cel",
        "Czarodziej",
        "czarodziejem",
        "Teleportacja",
        "Akcja wymuszona",
        "Pozytywne spotkanie",
        "eliksir",
        "Dar",
        "Pomoc",
        "RATUNEK PARAMETRÓW",
        "Spotkanie ratunkowe",
        "Strażnik",
        "Krasnolud",
        "Halbarad",
        "Balin",
        "Zasadzka orków",
        "Walka z mitycznym potworem",
        "Przeniesienie",
        "Elfy narzucają",
        "Koniec wymuszonego kierunku",
    ]

    znaczniki_charakterow = [
        "Spotkanie:",
        "Pozytywne spotkanie",
        "Spotkanie z nieprzychylnym czarodziejem",
        "Spotkanie ratunkowe",
    ]
    znaczniki_zwierzat = [
        "Zwierzę:",
        "Okazja na konia",
        "Udało się oswoić konia",
        "Próba oswojenia konia",
        "Bohater ma już konia",
    ]

    for rekord in rekordy:
        for wydarzenie in rekord.wydarzenia:
            obnizone_wydarzenie = wydarzenie.lower()
            if (
                "nie pojawił" in obnizone_wydarzenie
                or "nie pojawil" in obnizone_wydarzenie
                or "brak pomocy" in obnizone_wydarzenie
                or "żaden rzadki pomocnik" in obnizone_wydarzenie
                or "zaden rzadki pomocnik" in obnizone_wydarzenie
            ):
                continue
            jest_akcja_ratunkowa = (
                "RATUNEK PARAMETRÓW" in wydarzenie
                or "Akcja ratunkowa" in wydarzenie
                or "Spotkanie ratunkowe" in wydarzenie
                or "Ratunek zakończony" in wydarzenie
            )

            # W raporcie końcowym ratunek parametrów ma być zwięzły: pokazujemy
            # tylko informację, który parametr był zbyt niski, oraz rzeczywiste
            # spotkanie z bohaterem ratującym, jeśli takie spotkanie wystąpiło.
            if jest_akcja_ratunkowa and not (
                "Zbyt niski parametr" in wydarzenie
                or "Spotkanie ratunkowe" in wydarzenie
            ):
                continue

            if not any(zaznacz in wydarzenie for zaznacz in wazne_znaczniki):
                continue

            key = (rekord.liczba_krokow, wydarzenie)
            if key in zobaczone:
                continue
            zobaczone.add(key)

            etykiety: List[str] = []
            if any(zaznacz in wydarzenie for zaznacz in znaczniki_charakterow):
                etykiety.append("POSTAĆ")
            if any(zaznacz in wydarzenie for zaznacz in znaczniki_zwierzat):
                etykiety.append("ZWIERZĘ")
            if (
                "Zdarzenie ratunkowe" in wydarzenie
                or "RATUNEK PARAMETRÓW" in wydarzenie
                or "Akcja ratunkowa" in wydarzenie
                or "Strażnik" in wydarzenie
                or "Krasnolud" in wydarzenie
                or "Halbarad" in wydarzenie
                or "Balin" in wydarzenie
                or "Pomoc z terenu" in wydarzenie
                or "Poprawione parametry" in wydarzenie
                or "Ratunek zakończony" in wydarzenie
                or "wyłącznie zdarzenie poprawiające" in wydarzenie
            ):
                etykiety.append("RATUNEK PARAMETRÓW")

            if wydarzenie.startswith("[RATUNEK PARAMETRÓW]"):
                etykieta_tekst = ""
            else:
                etykieta_tekst = "" if not etykiety else "[" + ", ".join(etykiety) + "] "
            wydarzenia_w_raporcie.append(f"Krok {rekord.liczba_krokow}: {etykieta_tekst}{wydarzenie}")

    return wydarzenia_w_raporcie


def zbierz_wazne_zdarzenia(rekordy: List[RekordKroku]) -> List[str]:
    """
    Wybiera z historii zdarzenia, które warto pokazać w raporcie końcowym.
    """
    wazne: List[str] = []
    slowa_kluczowe = [
        "Spotkanie",
        "Element świata",
        "oswoić",
        "oswojenia",
        "Handel",
        "Chata Beorna",
        "Gra w kości",
        "Okazja na konia",
        "Zwierzę",
        "Znalezisko",
        "Niebezpieczne",
        "Cel",
        "Czarodziej",
        "czarodziejem",
        "Teleportacja",
        "Akcja wymuszona",
        "Pozytywne spotkanie",
        "eliksir",
        "Dar",
        "Pomoc",
        "Zdarzenie ratunkowe",
    ]

    for rekord in rekordy:
        for wydarzenie in rekord.wydarzenia:
            if any(keyword in wydarzenie for keyword in slowa_kluczowe):
                wazne.append(f"Krok {rekord.liczba_krokow}: {wydarzenie}")

    return wazne


def zbierz_spotkania_bohater_wazny(rekordy: List[RekordKroku]) -> List[str]:
    """
    Zbiera wszystkie spotkania z bohaterami i ważnymi postaciami.

    Do tej grupy trafiają zwykłe spotkania, pozytywne spotkanie zależne od
    misji i terenu oraz spotkania z nieprzychylnymi czarodziejami.
    """
    spotkania: List[str] = []
    znaczniki_charakterow = [
        "Spotkanie:",
        "Pozytywne spotkanie",
        "Spotkanie z nieprzychylnym czarodziejem",
    ]

    for rekord in rekordy:
        for wydarzenie in rekord.wydarzenia:
            if any(zaznacz in wydarzenie for zaznacz in znaczniki_charakterow):
                spotkania.append(f"Krok {rekord.liczba_krokow}: {wydarzenie}")

    return spotkania


def zbierz_spotkania_zwierzeta(rekordy: List[RekordKroku]) -> List[str]:
    """
    Zbiera wszystkie spotkania ze zwierzętami.

    Obejmuje zwykłe zdarzenia typu 'Zwierzę', zaplanowane okazje spotkania
    dzikiego konia oraz wynik próby oswojenia konia.
    """
    spotkania: List[str] = []
    znaczniki_zwierzat = [
        "Zwierzę:",
        "Okazja na konia",
        "Udało się oswoić konia",
        "Próba oswojenia konia",
        "Bohater ma już konia",
    ]

    for rekord in rekordy:
        for wydarzenie in rekord.wydarzenia:
            if any(zaznacz in wydarzenie for zaznacz in znaczniki_zwierzat):
                spotkania.append(f"Krok {rekord.liczba_krokow}: {wydarzenie}")

    return spotkania


def zbierz_oznacz_proby_ratowania_zycia(rekordy: List[RekordKroku]) -> List[str]:
    """
    Zbiera i wyraźnie oznacza większe próby ratowania parametrów życiowych.

    Chodzi o sytuacje, w których zdrowie, wytrzymałość albo witalność spadły
    poniżej 20 punktów i program uruchomił specjalne zdarzenie ratunkowe.
    """
    ratunki: List[str] = []

    for rekord in rekordy:
        if not any("Zdarzenie ratunkowe" in wydarzenie for wydarzenie in rekord.wydarzenia):
            continue

        wydarzenia_ratownicze = [
            wydarzenie
            for wydarzenie in rekord.wydarzenia
            if (
                "Zdarzenie ratunkowe" in wydarzenie
                or "RATUNEK PARAMETRÓW" in wydarzenie
                or "Akcja ratunkowa" in wydarzenie
                or "Strażnik" in wydarzenie
                or "Krasnolud" in wydarzenie
                or "Halbarad" in wydarzenie
                or "Balin" in wydarzenie
                or "Pomoc z terenu" in wydarzenie
                or "Poprawione parametry" in wydarzenie
                or "Ratunek zakończony" in wydarzenie
                or "wyłącznie zdarzenie poprawiające" in wydarzenie
            )
        ]
        for wydarzenie in wydarzenia_ratownicze:
            ratunki.append(f"[RATUNEK PARAMETRÓW] Krok {rekord.liczba_krokow}: {wydarzenie}")

    return ratunki


def dopasuj_do_celu_gdy_osiagniety(bohater: Bohater, ustawienia: UstawieniaWyprawy) -> List[str]:
    """
    Automatycznie ustawia bohatera dokładnie na celu, gdy znalazł się
    w odległości mniejszej niż ODLEGLOSC_DO_CELU.

    Dzięki temu raport końcowy pokazuje pozycję celu, a nie punkt leżący
    bardzo blisko celu. Warunek sukcesu jest teraz surowszy: odległość < 3.
    """
    cel = (ustawienia.cel_x, ustawienia.cel_y)
    celowy_dystans = odleglosc(bohater.pozycja(), cel)
    if 0 < celowy_dystans < ODLEGLOSC_DO_CELU:
        bohater.x = ustawienia.cel_x
        bohater.y = ustawienia.cel_y
        return [
            f"Cel: bohater znalazł się w odległości {celowy_dystans:.2f} od celu, "
            "czyli mniej niż 3 jednostki. Program ustawia go dokładnie w punkcie celu."
        ]
    return []


# -----------------------------------------------------------------------------
# Zakończenie wyprawy i punktacja
# -----------------------------------------------------------------------------


def sprawdz_koncowa_kondycja(
    bohater: Bohater,
    ustawienia: UstawieniaWyprawy,
    liczba_krokow: int,
) -> Optional[str]:
    """
    Sprawdza, czy wyprawa powinna się zakończyć.

    Istnieją co najmniej trzy warunki końcowe:
    - dotarcie do celu,
    - utrata parametrów przeżyciowych,
    - przekroczenie limitu kroków.
    """
    cel = (ustawienia.cel_x, ustawienia.cel_y)
    if odleglosc(bohater.pozycja(), cel) < ODLEGLOSC_DO_CELU:
        return "Bohater dotarł do celu wyprawy."

    if not bohater.zasoby.jest_zywy():
        nie_powiodlo_sie = [
            f"{nazwa}={wartosc}"
            for nazwa, wartosc in wartosc_parametrow_przezywalnosci(bohater).items()
            if wartosc <= 0
        ]
        if nie_powiodlo_sie:
            return "Bohater nie może kontynuować wyprawy. Parametr krytyczny: " + ", ".join(nie_powiodlo_sie) + "."
        return "Bohater utracił zdrowie, wytrzymałość albo witalność."

    if ustawienia.max_kroki != LIMIT_KROKOW and liczba_krokow >= ustawienia.max_kroki:
        return "Osiągnięto limit kroków wyprawy."

    return None



def klasyfikacja_wynikow(bohater: Bohater, ustawienia: UstawieniaWyprawy, powod: str) -> str:
    """
    Określa jakościowy wynik wyprawy: sukces, częściowy sukces albo porażkę.
    """
    celowy_dystans = odleglosc(bohater.pozycja(), (ustawienia.cel_x, ustawienia.cel_y))

    if celowy_dystans < ODLEGLOSC_DO_CELU:
        return "SUKCES - cel został osiągnięty."

    if not bohater.zasoby.jest_zywy():
        return "PORAŻKA - bohater nie był w stanie kontynuować wyprawy."

    if "limit" in powod.lower() and celowy_dystans <= ustawienia.rozmiar_swiata * 0.30:
        return "CZĘŚCIOWY SUKCES - nie dotarto do celu, ale bohater był już blisko."

    if bohater.zasoby.zdrowie >= 60 and bohater.zasoby.jedzenie + bohater.zasoby.woda >= 6:
        return "CZĘŚCIOWY SUKCES - wyprawa przerwana, ale bohater ma szansę wrócić."

    return "PORAŻKA - cel nie został osiągnięty, a sytuacja bohatera jest zła."



def oblicz_wynik(bohater: Bohater, ustawienia: UstawieniaWyprawy, rekordy: List[RekordKroku], wynik: str) -> int:
    """
    Oblicza końcowy punktowy wynik wyprawy.

    Podstawą jest suma zmian drukowanych po każdym kroku. Na końcu program
    dolicza korektę za rezultat wyprawy: sukces, częściowy sukces albo porażkę,
    pozostałą odległość od celu i długość wyprawy.
    """
    rezultat_krokow = rekordy[-1].wynik_po if rekordy else 0
    kalkulacja, _ = koncowy_wynik_kalkulacji(bohater, ustawienia, rekordy, wynik)
    return max(0, rezultat_krokow + kalkulacja)


# -----------------------------------------------------------------------------
# Główna pętla symulacji
# -----------------------------------------------------------------------------


def uwaga_konieczna_pomoc_kolejny_krok(bohater: Bohater) -> List[str]:
    """
    Zapisuje informację, że kolejny krok powinien być ratunkowy.

    Najpierw program sprawdza zasadę natychmiastową: gdy parametr spadł
    poniżej 10 i bohater ma właściwy eliksir, używa go od razu. Dopiero jeśli
    po tym nadal istnieje parametr poniżej progu ratunkowego, następny krok
    zostaje przeznaczony na jedną akcję ratunkową.
    """
    wiadomosci = dodaj_eliksir_ratujacy_zycie_gdy_potrzeba(bohater)
    krytyczne = krytyczne_parametry_przezywalnosci(bohater)
    if not krytyczne:
        return wiadomosci
    for nazwa in krytyczne:
        bohater.nazwy_osob_pomoc.add(nazwa)
    wiadomosci.append(
        "Uwaga: parametr przeżyciowy spadł poniżej 20. "
        "Następny krok zostanie przeznaczony na jedną akcję ratunkową."
    )
    return wiadomosci

def organizacja_wyprawy(ustawienia: UstawieniaWyprawy, bohater: Bohater) -> None:
    """
    Uruchamia całą symulację wyprawy.

    Funkcja wykonuje kolejne kroki, wypisuje raporty w terminalu, aktualizuje
    turtle i kończy symulację po spełnieniu warunku końcowego. Obsługuje także
    tryb „aż do skutku”, w którym nie ma zwykłego limitu kroków.
    """
    elementy = stworz_swiat(ustawienia)
    zajete_kroki = {SPOTKANIE_Z_ELFEM}
    spotkanie_z_czarodziejem = stworz_spotkania_czarodzieja(ustawienia, zajete_kroki)
    zasadzka_orkow = stworz_zasadzka_orkow(zajete_kroki)
    spotkanie_potworow = stworz_spotkanie_potwora(zajete_kroki)
    spotkania_konia = stworz_spotkanie_konia(zajete_kroki)
    pozytywne_spotkanie = stworz_pozytywne_spotkanie(ustawienia, zajete_kroki)
    spotkanie_elfa = stworz_spotkanie_elfa()
    poczatkowe_zasoby = bohater.zasoby.kopia()
    rekordy: List[RekordKroku] = []
    pogoda = wybierz_poczatkowa_pogode()
    kolejny_etap_zmiany_pogody = zaplanowana_nastepna_zmiana_pogody(1, ustawienia)

    wyswietl_podsumowanie_startu(ustawienia, bohater)
    print(f"Początkowa pogoda: {pogoda}\n")
    drukuj_harmonogram_czarodzieja(spotkanie_z_czarodziejem)
    drukuj_powiadomienie_o_zasadzce_orkow(zasadzka_orkow)
    drukuj_powiadomienie_o_spotkaniu_potwora(spotkanie_potworow)
    drukuj_powiadomienie_o_spotkaniu_elfa(spotkanie_elfa)
    drukuj_powiadomienie_o_spotkaniu_konia(spotkania_konia)
    drukuj_spotkanie_pozytywne(pozytywne_spotkanie)

    zobacz_turtle = konfiguruj_turtle(ustawienia, bohater, elementy)

    powod = "Symulacja zakończyła się bez podanej przyczyny."
    liczba_krokow = 0
    kumulacja_wyniku = 0

    while True:
        liczba_krokow += 1
        pogoda, wiadomosci_pogody, kolejny_etap_zmiany_pogody = mozliwa_zmiana_pogody(
            liczba_krokow,
            pogoda,
            kolejny_etap_zmiany_pogody,
            ustawienia,
        )

        pozycja_przed = bohater.pozycja()
        zasoby_przed = bohater.zasoby.kopia()
        wydarzenia: List[str] = []
        wydarzenia.extend(wiadomosci_pogody)

        akcja = "marsz"
        pomin_wiecej_wydarzen = False

        # Zaplanowane zdarzenia specjalne mają pierwszeństwo przed zwykłą akcją
        # i przed ratunkiem parametrów, ponieważ ich kroki są losowane na początku
        # wyprawy. Dzięki temu zasadzka orków, potwór, elfy i czarodzieje nie
        # znikają tylko dlatego, że bohater akurat był osłabiony.
        wiadomosci_czarodzieja = dodaj_zaplanowane_spotkania_czarodzieja(
            liczba_krokow,
            bohater,
            ustawienia,
            elementy,
            spotkanie_z_czarodziejem,
        )

        if wiadomosci_czarodzieja:
            akcja = "spotkanie z nieprzychylnym czarodziejem"
            wydarzenia.extend(wiadomosci_czarodzieja)
            pomin_wiecej_wydarzen = True
            if ma_krytyczne_parametry_przezywalnosci(bohater):
                wydarzenia.extend(uwaga_konieczna_pomoc_kolejny_krok(bohater))
        else:
            wiadomosci_potwora = dodaj_zaplanowane_spotkanie_potwora(
                liczba_krokow,
                bohater,
                ustawienia,
                spotkanie_potworow,
            )

            if wiadomosci_potwora:
                akcja = "walka z mitycznym potworem"
                wydarzenia.extend(wiadomosci_potwora)
                pomin_wiecej_wydarzen = True
                if ma_krytyczne_parametry_przezywalnosci(bohater):
                    wydarzenia.extend(uwaga_konieczna_pomoc_kolejny_krok(bohater))
            else:
                wiadomosc_ork = organizacja_zaplanowanej_zasadzki_orkow(
                    liczba_krokow,
                    bohater,
                    ustawienia,
                    pogoda,
                    zasadzka_orkow,
                )

                if wiadomosc_ork:
                    akcja = "zasadzka orków"
                    wydarzenia.extend(wiadomosc_ork)
                    pomin_wiecej_wydarzen = True
                    if ma_krytyczne_parametry_przezywalnosci(bohater):
                        wydarzenia.extend(uwaga_konieczna_pomoc_kolejny_krok(bohater))
                else:
                    wiadomosci_elfa = dodaj_zaplanowane_spotkanie_elfa(
                        liczba_krokow,
                        bohater,
                        ustawienia,
                        pogoda,
                        spotkanie_elfa,
                    )

                    if wiadomosci_elfa:
                        akcja = "spotkanie z leśnymi elfami"
                        wydarzenia.extend(wiadomosci_elfa)
                        pomin_wiecej_wydarzen = True
                        if ma_krytyczne_parametry_przezywalnosci(bohater):
                            wydarzenia.extend(uwaga_konieczna_pomoc_kolejny_krok(bohater))
                    else:
                        krok_ratunkowy = akcja_ratunkowa_potrzebna(bohater)

                        if krok_ratunkowy:
                            akcja = "akcja ratunkowa"
                            wydarzenia.extend(dodaj_akcje_ratunkowa_gdy_potrzebna(bohater, ustawienia))
                            pomin_wiecej_wydarzen = True
                        elif bohater.wymuszone_kierunki_pozostale_kroki > 0:
                            akcja = f"marsz wymuszony ({bohater.powod_wymuszonego_kierunku})"
                            wydarzenia.extend(wykonaj_wymuszony_marsz(bohater, ustawienia, pogoda))
                            pomin_wiecej_wydarzen = True
                            if ma_krytyczne_parametry_przezywalnosci(bohater):
                                wydarzenia.extend(uwaga_konieczna_pomoc_kolejny_krok(bohater))
                        else:
                            if ustawienia.tryb_sterowania == "manualny":
                                akcja = wybierz_akcje_reczna(bohater)
                            else:
                                akcja = wybierz_akcje_automatyczna(bohater)

                            wiadomosci_akcji = wykonaj_akcje(akcja, bohater, ustawienia, pogoda, liczba_krokow, elementy)
                            wydarzenia.extend(wiadomosci_akcji)

                            if ma_krytyczne_parametry_przezywalnosci(bohater):
                                wydarzenia.extend(uwaga_konieczna_pomoc_kolejny_krok(bohater))
                                pomin_wiecej_wydarzen = True
                            else:
                                wiadomosci_elementu = zastosuj_elementy_swiata(bohater, ustawienia, elementy)
                                wydarzenia.extend(wiadomosci_elementu)

                                if ma_krytyczne_parametry_przezywalnosci(bohater):
                                    wydarzenia.extend(uwaga_konieczna_pomoc_kolejny_krok(bohater))
                                    pomin_wiecej_wydarzen = True

        # Jedno pozytywne spotkanie związane z misją i terenem. Nie dokładamy go
        # do kroku ratunkowego ani do kroku po krytycznym spadku parametrów,
        # ponieważ obowiązuje zasada jednej akcji w kroku.
        if not pomin_wiecej_wydarzen:
            wiadomosci_pozytywne = dodaj_zaplanowane_spotkanie_pozytywne(
                liczba_krokow,
                bohater,
                ustawienia,
                pozytywne_spotkanie,
            )
            wydarzenia.extend(wiadomosci_pozytywne)

            if ma_krytyczne_parametry_przezywalnosci(bohater):
                wydarzenia.extend(uwaga_konieczna_pomoc_kolejny_krok(bohater))
                pomin_wiecej_wydarzen = True

        if not pomin_wiecej_wydarzen:
            wiadomosci_losowe = dodaj_losowe_zdarzenie(bohater, ustawienia)
            wydarzenia.extend(wiadomosci_losowe)

            if ma_krytyczne_parametry_przezywalnosci(bohater):
                wydarzenia.extend(uwaga_konieczna_pomoc_kolejny_krok(bohater))
                pomin_wiecej_wydarzen = True

        # Dodatkowe zdarzenia zależne od poziomu trudności mogą pojawić się
        # niezależnie od zwykłych zdarzeń losowych, ale nie wtedy, gdy bohater
        # jest w trybie ratunkowym lub właśnie spadł poniżej progu bezpieczeństwa.
        if not pomin_wiecej_wydarzen:
            wiadomosci_trudnosci = dodaj_zdarzenie_niepozadane(bohater, ustawienia, pogoda)
            wydarzenia.extend(wiadomosci_trudnosci)

            if ma_krytyczne_parametry_przezywalnosci(bohater):
                wydarzenia.extend(uwaga_konieczna_pomoc_kolejny_krok(bohater))
                pomin_wiecej_wydarzen = True

        # Długie wyprawy dają dodatkowe, zaplanowane okazje na oswojenie konia.
        # Próba nie jest wykonywana w kroku ratunkowym ani po spadku parametrów
        # poniżej 20, żeby nie łączyć dwóch akcji w jednej turze.
        if not pomin_wiecej_wydarzen:
            wiadomosc_kon = zrealizuj_zaplanowane_spotkanie_kon(liczba_krokow, bohater, spotkania_konia)
            wydarzenia.extend(wiadomosc_kon)

            if ma_krytyczne_parametry_przezywalnosci(bohater):
                wydarzenia.extend(uwaga_konieczna_pomoc_kolejny_krok(bohater))

        # Po wszystkich zdarzeniach jeszcze raz pilnujemy granic świata,
        # limitu przenoszenia jedzenia i picia oraz surowszego warunku sukcesu.
        wydarzenia.extend(wymus_granice_swiata(bohater, ustawienia))
        bohater.zasoby.zacisk()
        wydarzenia.extend(wymus_limit_przechowywania(bohater))
        wydarzenia.extend(dodaj_eliksir_ratujacy_zycie_gdy_potrzeba(bohater))
        wydarzenia.extend(dopasuj_do_celu_gdy_osiagniety(bohater, ustawienia))

        pozycja_po = bohater.pozycja()
        zasoby_po = bohater.zasoby.kopia()

        wyjasnienie = opis_etapow_wyprawy(akcja, pogoda, bohater, ustawienia)
        rekord = RekordKroku(
            liczba_krokow=liczba_krokow,
            akcja=akcja,
            pozycja_przed=pozycja_przed,
            pozycja_po=pozycja_po,
            zasoby_przed=zasoby_przed,
            zasoby_po=zasoby_po,
            wydarzenia=wydarzenia,
            wyjasnienie=wyjasnienie,
        )
        wynik_delta, wynik_szczegoly = policz_delte_wynik_krokow(rekord, ustawienia)
        rekord.wynik_przed = kumulacja_wyniku
        rekord.wynik_delta = wynik_delta
        rekord.wynik_po = kumulacja_wyniku + wynik_delta
        rekord.wynik_szczegoly = wynik_szczegoly
        kumulacja_wyniku = rekord.wynik_po
        rekordy.append(rekord)

        drukuj_zapis_operacji(rekord, bohater)
        aktualizacja_sciezki_turtle(zobacz_turtle, bohater)

        koncowy_powod = sprawdz_koncowa_kondycja(bohater, ustawienia, liczba_krokow)
        if koncowy_powod is not None:
            powod = koncowy_powod
            break

        if ustawienia.max_kroki == LIMIT_KROKOW and liczba_krokow >= TECHNICZNY_LIMIT_KROKOW:
            powod = (
                "Osiągnięto techniczny limit bezpieczeństwa programu "
                f"({TECHNICZNY_LIMIT_KROKOW} kroków) w trybie 'aż do skutku'."
            )
            break

        # Krótka pauza poprawia czytelność automatycznej symulacji w terminalu.
        if ustawienia.tryb_sterowania == "automatyczny":
            time.sleep(0.05)

    wynik = klasyfikacja_wynikow(bohater, ustawienia, powod)
    rezultat = oblicz_wynik(bohater, ustawienia, rekordy, wynik)

    zaznacz_punkt_koniec_turtle(zobacz_turtle, bohater)
    drukuj_koncowy_raport(ustawienia, bohater, rekordy, poczatkowe_zasoby, powod, wynik, rezultat)
    zobacz_rysunek_zamknij_turtle(zobacz_turtle)

def opis_etapow_wyprawy(
    akcja: str,
    pogoda: str,
    bohater: Bohater,
    ustawienia: UstawieniaWyprawy,
) -> str:
    """
    Tworzy krótkie wyjaśnienie zmian w danym kroku.

    Wyjaśnienie mówi, dlaczego zmieniła się pozycja lub zasoby.
    """
    celowy_dystans = odleglosc(bohater.pozycja(), (ustawienia.cel_x, ustawienia.cel_y))
    predkosc_w_terenie = USTAWIENIA_TERENU[ustawienia.typ_terenu]["speed"]
    predkosc_podczas_pogody = USTAWIENIA_POGODY[pogoda]["speed"]

    if akcja in ("marsz", "zmiana kierunku"):
        return (
            f"Ruch zależał od wytrzymałości, witalności, terenu i pogody. "
            f"Współczynnik terenu={predkosc_w_terenie:.2f}, pogody={predkosc_podczas_pogody:.2f}. "
            f"W trybie automatycznym zwykła korekcja kąta odbywa się co {ODSTEP_MIEDZY_KOREKTAMI_POLOZENIA} kroków. "
            f"Odległość od celu po kroku: {celowy_dystans:.2f}."
        )
    if akcja == "spotkanie z nieprzychylnym czarodziejem":
        return (
            "Zaplanowane spotkanie czarodzieja przerwało zwykły ruch. "
            "Bohater został przeniesiony do innego punktu mapy, wykonał akcję "
            f"wymuszoną przez to miejsce i będzie kontynuował trasę. Odległość od celu: {celowy_dystans:.2f}."
        )
    if akcja == "akcja ratunkowa":
        return (
            "Parametry przeżyciowe były zbyt niskie. "
            "Ten krok został przeznaczony tylko na jedną dostępną akcję ratunkową. "
            "Jeżeli ratowany parametr nadal nie przekroczy 50 punktów, następny krok "
            "również będzie krokiem ratunkowym."
        )
    if akcja == "zasadzka orków":
        return (
            "Zasadzka odwróciła ostatnio przyjęty kierunek marszu. "
            "Bohater przez kilka kroków będzie uciekał bez normalnej korekcji trasy."
        )
    if akcja == "walka z mitycznym potworem":
        return (
            "Potwór przerwał zwykłą podróż i przeniósł bohatera na punkt oddalony "
            "od celu o połowę szerokości świata. Po walce bohater znów zna idealny kierunek do celu."
        )
    if akcja == "spotkanie z leśnymi elfami":
        return (
            "Leśne elfy przekazały eliksiry i dukaty, ale narzuciły random kierunek marszu "
            "na 10 kroków, więc zwykła nawigacja jest czasowo zablokowana."
        )
    if akcja.startswith("marsz wymuszony"):
        return (
            "Bohater idzie pod kierunkiem wymuszonym przez wcześniejsze zdarzenie. "
            "W tym kroku nie wybiera pobliskich lokacji i nie koryguje kursu do celu."
        )
    if akcja == "polowanie":
        return (
            "Bohater poświęcił krok na zdobycie jedzenia. "
            "Polowanie może dać dużo żywności, ale zużywa strzały i siły."
        )
    if akcja == "szukanie wody i roślin":
        return (
            "Bohater szukał zasobów w okolicy. "
            "Ta akcja zwykle jest bezpieczniejsza niż polowanie, ale daje mniejsze zyski."
        )
    if akcja == "odpoczynek":
        return (
            "Bohater nie przesunął się, ale odzyskał część sił. "
            "Odpoczynek zużywa jedzenie i picie."
        )
    return "W tym kroku wykonano akcję specjalną albo nieznaną."


# -----------------------------------------------------------------------------
# Uruchamianie programu
# -----------------------------------------------------------------------------


def main() -> None:
    """
    Główna funkcja programu.

    Pozwala wielokrotnie uruchomić symulację z nowymi parametrami.
    """
    while True:
        wyswietl_wprowadzenie()
        ustawienia, bohater = wczytaj_parametry_poczatkowe()
        organizacja_wyprawy(ustawienia, bohater)

        znowu = wczytaj_tak_nie("Czy chcesz uruchomić nową wyprawę?", False)
        if not znowu:
            print("Dziękuję za skorzystanie z symulatora. Do zobaczenia na szlaku!")
            break


if __name__ == "__main__":
    main()
