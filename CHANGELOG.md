# Changelog – Čeština pro Higurashi When They Cry Hou: Ch.1 Onikakushi

Autor překladu: **bendr251** (pomocí Gemini Neon)  
Kompatibilita: **07th-Mod** (japonský dabing + necenzurovaný obsah)

---

## v1.5.4 (2027-01-01)
### Drobné opravy instalátoru a sjednocení verze
- **Opraveno zalamování textu v okně Nápověda:** Text u popisu oranžové kontrolky se už na pravém okraji neořezává.
- **Opraveno přepínání volby F10 menu při změně složky:** Při přepnutí na jinou složku bez češtiny se zaškrtávátko F10 menu správně vrátí do výchozího (nezaškrtnutého) stavu.
- **Aktualizována verze na v1.5.4** v instalátoru, v herním Nastavení i v hlavičce F10 menu 07th-Modu.

---

## v1.5.3 (2027-01-01)
### Sjednocení zobrazené verze ve hře
- **Aktualizováno číslo verze v herním rozhraní:** Popisek verze v levém dolním rohu obrazovky *Nastavení* i v hlavičce pokročilého F10 menu 07th-Modu nyní správně zobrazuje **v1.5.3** v souladu s instalátorem.

---

## v1.5.2 (2027-01-01)
### Vylepšení instalátoru
- **Oranžová kontrolka pro dostupnou aktualizaci:** Pokud instalátor ve hře najde starší verzi češtiny, kontrolka **Stav češtiny** i její popisek se nově rozsvítí oranžově (aktualizována i legenda v okně *Nápověda*), aby bylo na první pohled vidět, že je k dispozici novější verze.

---

## v1.5.1 (2027-01-01)
### Vylepšení a opravy instalátoru
- **Chytrá detekce aktualizací:** Při nalezení starší verze češtiny instalátor přehledně nabídne **Aktualizovat češtinu (vX.Y → v1.5.1)** a automaticky zachová vaši předchozí volbu překladu F10 menu.
- **Lepší vyhledání hry:** Instalátor nově automaticky načítá všechny knihovny Steamu (i na jiných discích nebo ve vlastních složkách).
- **Bezpečnější instalace a odinstalace:**
  - Před úpravou souborů instalátor zkontroluje, zda právě neběží hra, a ověří práva zápisu (u složek v *Program Files* nabídne automatické spuštění jako správce).
  - Záloha původních souborů se vytváří bezpečně tak, aby při případném přerušení nezůstala neúplná, a po čisté odinstalaci se uklidí (takže po aktualizaci 07th-Modu vznikne vždy aktuální záloha).
  - Při přeinstalaci bez zaškrtnutého F10 menu instalátor korektně vrátí původní anglické F10 menu ze zálohy.
  - Přidána ochrana proti nechtěnému zavření okna během instalace a bezpečné ošetření dlouhé kompilace skriptů.

---

## v1.5 (2026-12-31)
### Kompletní AI literární korektura celé hry
- **Kompletní redakce všech 80 skriptů hry (12 658 řádků):** Celý hlavní příběh (Prolog, Den 0, kapitoly 1–11), všech 20 Tipů, bonusová část (*Závěrečná debata*) i obě větve 07th-Modu prošly systematickou jazykovou a literární korekturou v kontextu scén.
- **Vylepšeno celkem 1 315 řádků (430 zásadních a 885 stylistických úprav):**
  - Odstraněny kostrbaté formulace, doslovné překlady z angličtiny („překladatelština“) a zbytečné opakování slov v těsně sousedících větách.
  - Opraveny drobné významové nepřesnosti, slovní záměny a předložkové vazby (např. *odplata* → *oplátka*, *zajížďka* → *zacházka* při chůzi pěšky, *kámen na tuš* → *mistička na tuš*, *odpočítávala* → *počítala* na prstech, *na zapadákově* → *v zapadákově*).
  - Sjednocen a uhlazen mluvený projev postav i přirozené přechody u rozdělených dialogů (včetně Reniných dovětků *„…viď? Viď?“* a *„…dobře? Dobře!“* místo strojeného *„…asi?“ / „…ano?“*).

---

## v1.4 (2026-12-31)
### Jazyková korektura a přirozenější čeština
- **Opraveny nepřirozené koncovky „, ano.“ u Riky** v 1. kapitole (např. *„…Tak, předsedkyně Mii, zavel prosím k jídlu!“*), které vznikly doslovným převodem jejího japonského řečového tiku.
- **Vyčištěny drobné anglicismy a kostrbaté formulace napříč celou hrou:**
  - *„detektive Ooishi-san“* → *„Ooishi-san“* (odstraněno zdvojené oslovení),
  - *„Aye aye, sir, věru!!!“* → *„Rozkaz, pane, věru!!!“*,
  - *„nějaký ječný čaj“* → *„ječný čaj“*, *„udělat rozhodnutí“* → *„rozhodnout se“*, *„Díky za optání, ano.“* → *„Ano, díky za optání.“*, *„Nemůžu si pomoct, ale doufám…“* → *„Snad…“* a zjemněno opakování *„však víš“* u Riky.

---

## v1.3 (2026-12-30)
### Opravy vzhledu menu a UI
- **Obnoven originální grafický styl všech tlačítek a dialogových oken:** Všechna přeložená tlačítka v hlavním menu (*NOVÁ HRA*, *POKRAČOVAT*, *NASTAVENÍ*, *EXTRA*, *KONEC*), v herním menu, v potvrzovacích oknech (*OPRAVDU?*, *ANO / NE*, *ULOŽIT POZICI?*, *NAČÍST POZICI?*, *SMAZAT ULOŽENÍ?*), u tlačítka *ZAVŘÍT*, *ZPĚT* i u rychlého ukládání nyní mají přesné původní bílé orámování, vnější záři a styl písma (černé písmo s bílou září v klidovém stavu, bílé při najetí myší a tmavé při stisku) – k nerozeznání od originálu.
- Opravena horní bílá linka rámečku u všech potvrzovacích a dialogových oken.

---

## v1.2 (2026-12-30)
### Novinky v překladu a instalátoru
- **Přeloženo F10 menu 07th-Modu (volitelná funkce):** Do češtiny bylo přeloženo celé pokročilé menu 07th-Modu (klávesa `F10`) včetně popisků všech voleb, klávesových zkratek, nastavení rozlišení, výběru zvuku, řešení problémů i horních informačních hlášek ve hře.
- **Volitelné zaškrtávátko s bezpečnostní pojistkou v instalátoru:** Překlad F10 menu je v instalátoru jako volitelná možnost navíc. Instalátor před úpravou automaticky ověří verzi 07th-Modu (SHA-256) – pokud má uživatel jinou verzi módu, tuto část bezpečně přeskočí a nainstaluje jen samotnou češtinu hry, aby nic nerozbil.
- Automatická záloha a obnova původního `Assembly-CSharp.dll` při odinstalaci.

---

## v1.1 (2026-12-30)
### Opravy v překladu a rozhraní
- **Opravené překrývání textu v Nastavení:** Popisek `ZOBRAZENÍ / POMĚR STRAN` zkrácen na `ROZLIŠENÍ`, aby se nepřekrýval s tlačítky rozlišení.
- **Doložen překlad tlačítek v Nastavení, Extra a mezikapitole:** Přeložena všechna dynamická tlačítka (*ZAP / VYP*, *Zobrazit menu / Skrýt okno*, *Konzole / Remake*, *Čeština*, *Výchozí 1280x720*, *Celá obrazovka*, *Pokračovat*, *Uložit / Načíst*, *Zobrazit TIPY*, *Výběr kapitoly*, *Závěrečná debata*, *Zpět*).
- **Přidán kredit překladu do Nastavení:** Zobrazen podpis *„Přeložil bendr251 pomocí Gemini Neon • v1.1“*.

### Vylepšení instalátoru
- Zjednodušena instalace – instalátor nyní vždy automaticky nainstaluje kompletní češtinu včetně menu/UI a rovnou překompiluje skripty.
- Přidány živé výrazy Reny (mění výraz při najetí myší na instalaci a odinstalaci).
- Přidán klikací odkaz na stažení 07th-Modu (`https://07th-mod.com`) přímo v okně Nápovědy i v chybové hlášce.

---

## v1.0 (2026-12-30)
- **První kompletní vydání českého překladu** pro *Higurashi When They Cry Hou – Ch.1 Onikakushi* s 07th-Modem.
- Kompletně přeložen celý hlavní příběh (Prolog, Den 0, Kapitoly 1–11), všech 20 Tipů a bonusová část, včetně obou větví 07th-Modu (necenzurovaná i dabovaná verze).
- Přeloženo herní menu, rozhraní (UI) a textové grafiky ve hře.
- Vydán samostatný grafický `.exe` instalátor pro Windows s automatickou detekcí hry, kontrolou 07th-Modu, zálohou a možností odinstalace.
