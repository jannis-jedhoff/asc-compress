# Verlustfreie Kompression von ASCII-Rasterdaten unter Erhaltung der Verzeichnisstruktur

**Wissenschaftliche technische Dokumentation / Preprint**  
**Version:** 1.0  
**Datum:** 12. Juli 2026  
**Autorenschaft:** noch einzutragen  
**Softwareartefakt:** `asc_compressor_gui.py`

## Zusammenfassung

Diese Arbeit beschreibt ein reproduzierbares Verfahren zur verlustfreien Kompression von ASCII-Rasterdateien (ASC) mit GZIP. Ziel ist die Reduktion des Speicherbedarfs, ohne die in den Quelldateien enthaltene Bytefolge nach einer Dekompression zu verändern. Die Dateien werden rekursiv erfasst, relativ zu einem gewählten Eingabeverzeichnis abgebildet und unter Erhaltung der Verzeichnisstruktur in einem Ausgabeverzeichnis gespeichert. Die Datenintegrität wird für jede Datei durch den Vergleich kryptographischer SHA-256-Prüfsummen des Originals und des dekomprimierten Datenstroms nachgewiesen. Eine exemplarische Anwendung auf 24 ASC-Dateien reduzierte den Speicherbedarf von 44.371.808 Byte auf 4.128.910 Byte. Dies entspricht einer Einsparung von 90,69 %.

**Schlüsselwörter:** ASC, ASCII-Raster, verlustfreie Kompression, GZIP, DEFLATE, SHA-256, Datenintegrität, Reproduzierbarkeit

## 1. Einleitung

ASCII-Rasterdateien speichern räumlich angeordnete Mess- oder Modelldaten als Text. Die textuelle Darstellung erleichtert Austausch, Prüfung und Verarbeitung, verursacht gegenüber binären Darstellungen jedoch häufig einen hohen Speicherbedarf. Wiederkehrende Zahlenwerte, Trennzeichen und Zeilenstrukturen erzeugen statistische Redundanz, die sich durch verlustfreie Datenkompression reduzieren lässt.

Das hier untersuchte Verfahren verwendet GZIP mit dem DEFLATE-Verfahren. Anders als bei verlustbehafteten Ansätzen werden weder Zahlenwerte gerundet noch Rasterzellen entfernt oder Metadaten semantisch umgeformt. Nach ordnungsgemäßer Dekompression muss exakt dieselbe Bytefolge wie vor der Kompression vorliegen.

## 2. Zielsetzung und Anforderungen

Das Verfahren erfüllt folgende Anforderungen:

1. rekursive Erfassung aller Dateien mit der Endung `.asc`, unabhängig von deren Groß- und Kleinschreibung;
2. verlustfreie Kompression jeder Quelldatei als `.asc.gz`;
3. unveränderte Aufbewahrung der Quelldateien;
4. Erhaltung sämtlicher relativer Unterverzeichnisse;
5. atomische Erzeugung der Zieldateien;
6. kryptographische Verifikation des dekomprimierten Inhalts;
7. quantitative Auswertung von Kompressionsverhältnis und Speicherersparnis.

## 3. Mathematische Grundlagen

### 3.1 Verlustfreiheit

Sei

- \(x \in \{0,1\}^{*}\) die endliche Bytefolge einer ASC-Datei,
- \(C\) die Kompressionsfunktion und
- \(D\) die zugehörige Dekompressionsfunktion.

Das Verfahren ist genau dann verlustfrei, wenn für jede zulässige Eingabe gilt:

$$
D(C(x)) = x.
$$

Diese Bedingung bezieht sich auf die vollständige Bytefolge. Damit bleiben insbesondere Zahlenrepräsentationen, Leerzeichen, Zeilenumbrüche, Kopfzeilen und die Reihenfolge sämtlicher Rasterwerte erhalten.

### 3.2 Komprimierte Größe und Kompressionsverhältnis

Für \(n\) Quelldateien seien \(O_i\) die jeweilige Originalgröße und \(K_i\) die komprimierte Größe in Byte. Die Gesamtgrößen sind

$$
O_{\mathrm{ges}} = \sum_{i=1}^{n} O_i
$$

und

$$
K_{\mathrm{ges}} = \sum_{i=1}^{n} K_i.
$$

Das dimensionslose Kompressionsverhältnis \(r\) ist definiert als

$$
r = \frac{K_{\mathrm{ges}}}{O_{\mathrm{ges}}}.
$$

Ein Wert von \(r < 1\) kennzeichnet eine Größenreduktion. Der nach der Kompression benötigte Speicheranteil in Prozent beträgt

$$
P_{\mathrm{rest}} = 100 \cdot r.
$$

### 3.3 Relative und absolute Speicherersparnis

Die absolute Speicherersparnis \(E_{\mathrm{abs}}\) ergibt sich zu

$$
E_{\mathrm{abs}} = O_{\mathrm{ges}} - K_{\mathrm{ges}}.
$$

Die relative Speicherersparnis \(E_{\mathrm{rel}}\) in Prozent ist

$$
E_{\mathrm{rel}} = 100 \cdot \left(1 - \frac{K_{\mathrm{ges}}}{O_{\mathrm{ges}}}\right).
$$

### 3.4 Integritätsprüfung mittels SHA-256

Sei \(H\) die Hashfunktion SHA-256. Für jede Datei wird geprüft, ob

$$
H(x_i) = H(D(C(x_i))).
$$

Die Gleichheit der Hashwerte stellt eine praktisch belastbare Integritätsprüfung dar. Sie ersetzt im mathematisch strengen Sinn keinen formalen Identitätsbeweis, da Hashfunktionen theoretisch Kollisionen besitzen können. Für die technische Verifikation unbeabsichtigter Änderungen bietet SHA-256 jedoch eine sehr hohe Sicherheit. Entscheidend ist zusätzlich, dass die Hashwerte über die tatsächlich gelesenen Originalbytes und den unmittelbar dekomprimierten Datenstrom berechnet werden.

## 4. Kompressionsverfahren

GZIP kapselt einen DEFLATE-Datenstrom. DEFLATE kombiniert zwei Grundideen:

1. **LZ77-basierte Wörterbuchkodierung:** Wiederkehrende Bytefolgen werden durch Verweise auf bereits verarbeitete Daten ersetzt.
2. **Huffman-Kodierung:** Häufig vorkommende Symbole beziehungsweise Zwischencodes erhalten kürzere Bitdarstellungen als seltene Symbole.

ASC-Raster enthalten häufig wiederkehrende Werte, Vorzeichen, Dezimalstellen, Leerzeichen und Zeilentrenner. Diese Redundanz erklärt die typischerweise hohe Komprimierbarkeit. Die konkrete Rate hängt von Werteverteilung, räumlicher Homogenität, Zahlenformat und Dateigröße ab.

Die Software verwendet die GZIP-Kompressionsstufe 9. Diese Stufe priorisiert eine geringe Zieldateigröße gegenüber der Kompressionsgeschwindigkeit. Sie verändert nicht die Verlustfreiheit des Verfahrens.

## 5. Erhaltung der Verzeichnisstruktur

Seien \(S\) das Wurzelverzeichnis der Eingabe, \(T\) das Wurzelverzeichnis der Ausgabe und \(p_i\) der vollständige Pfad einer Quelldatei. Der relative Pfad wird durch

$$
r_i = \operatorname{relpath}(p_i, S)
$$

bestimmt. Der Zielpfad lautet anschließend

$$
q_i = T \mathbin{/} \operatorname{parent}(r_i) \mathbin{/}
\left(\operatorname{name}(r_i) + \texttt{".gz"}\right).
$$

Beispiel:

```text
Eingabe/2025/Oktober/messung.asc
Ausgabe/2025/Oktober/messung.asc.gz
```

Damit ist die Abbildung zwischen Quell- und Zieldatei eindeutig, solange die Quelldateien innerhalb des Eingabebaums eindeutige relative Pfade besitzen.

## 6. Implementierung und Sicherheitsmerkmale

Die Referenzimplementierung ist eine grafische Python-Anwendung auf Basis von Tkinter. Ihre Verarbeitung erfolgt in folgenden Schritten:

1. Auswahl eines Eingabe- und eines Ausgabeverzeichnisses;
2. rekursive Ermittlung der ASC-Dateien;
3. Berechnung des relativen Quellpfads;
4. Anlage des korrespondierenden Zielverzeichnisses;
5. blockweises Lesen und Komprimieren mit konstant begrenztem Arbeitsspeicher;
6. Schreiben in eine temporäre Datei;
7. Dekompression der temporären Datei und SHA-256-Vergleich;
8. atomisches Ersetzen der endgültigen Zieldatei bei erfolgreicher Prüfung;
9. Ausgabe von Fortschritt, Fehlern und aggregierter Größenstatistik.

Das temporäre Schreiben verhindert, dass eine abgebrochene Verarbeitung als reguläre `.asc.gz`-Datei erscheint. Erst nach erfolgreicher Integritätsprüfung erhält das Ergebnis seinen endgültigen Namen. Die Originaldatei wird ausschließlich lesend geöffnet.

## 7. Exemplarische Ergebnisse

Das Verfahren wurde auf einem Datensatz aus 24 stündlichen ASC-Rasterdateien angewendet. Die beobachteten Gesamtgrößen betrugen:

| Messgröße | Wert |
|---|---:|
| Anzahl der Dateien | 24 |
| Originalgröße | 44.371.808 Byte |
| Komprimierte Größe | 4.128.910 Byte |
| Absolute Ersparnis | 40.242.898 Byte |
| Verbleibender Speicheranteil | 9,31 % |
| Relative Speicherersparnis | 90,69 % |

Die Berechnung des Kompressionsverhältnisses ergibt

$$
r = \frac{4\,128\,910}{44\,371\,808} \approx 0{,}09305.
$$

Somit werden ungefähr 9,31 % des ursprünglichen Speicherplatzes benötigt. Die relative Ersparnis beträgt

$$
E_{\mathrm{rel}}
= 100 \cdot (1 - 0{,}09305)
\approx 90{,}69\,\%.
$$

Für alle 24 Dateien stimmte die SHA-256-Prüfsumme des Originals mit jener des dekomprimierten Datenstroms überein.

## 8. Reproduzierbarkeit

### 8.1 Voraussetzungen

- Python 3.9 oder neuer;
- Python-Standardbibliothek einschließlich Tkinter;
- Lesezugriff auf den Eingabeordner;
- Schreibzugriff auf den Ausgabeordner;
- ausreichend freier Speicherplatz für die komprimierten Dateien.

### 8.2 Ausführung unter macOS

```bash
/usr/bin/python3 asc_compressor_gui.py
```

Nach Auswahl der Verzeichnisse startet die Schaltfläche **Komprimierung starten** die Verarbeitung. Die Anwendung meldet für jeden erfolgreichen Vorgang den relativen Dateipfad und zeigt abschließend Gesamtgrößen sowie Speicherersparnis an.

### 8.3 Unabhängige Dekompressionsprüfung

Eine erzeugte Datei kann mit standardkonformen GZIP-Werkzeugen geprüft und entpackt werden:

```bash
gzip -t messung.asc.gz
gzip -dk messung.asc.gz
```

Eine zusätzliche bytegenaue Prüfung ist beispielsweise möglich mit:

```bash
shasum -a 256 messung.asc
gzip -dc messung.asc.gz | shasum -a 256
```

Beide ausgegebenen SHA-256-Werte müssen identisch sein.

## 9. Grenzen und Gültigkeitsbereich

Die erzielbare Kompressionsrate ist datensatzabhängig und kann nicht allgemein garantiert werden. Bereits komprimierte oder stark entropische Inhalte weisen üblicherweise geringere Einsparungen auf. SHA-256 prüft Byteidentität, nicht die fachliche Plausibilität der Rasterwerte. Weiterhin ersetzt diese technische Dokumentation kein externes Peer-Review. Die Bezeichnung *Preprint* kennzeichnet den Status als reproduzierbare, jedoch nicht begutachtete Veröffentlichung.

## 10. Schlussfolgerung

Die beschriebene Methode reduziert den Speicherbedarf textbasierter ASC-Raster erheblich, ohne deren Inhalt nach der Dekompression zu verändern. Die Kombination aus rekursiver Pfadabbildung, atomischer Dateierzeugung und SHA-256-Verifikation bietet ein robustes Verfahren für größere, hierarchisch organisierte Datensammlungen. Im exemplarischen Datensatz wurde eine Speicherersparnis von 90,69 % erreicht und die Byteidentität sämtlicher Dateien bestätigt.

## Erklärung zur Datenintegrität

Die Software nimmt keine numerische Transformation der ASC-Daten vor. Insbesondere erfolgen keine Rundung, Quantisierung, Interpolation, Neuskalierung oder Entfernung von Rasterzellen. Die Aussage zur Unverändertheit bezieht sich auf die nach der Dekompression rekonstruierte Bytefolge.

