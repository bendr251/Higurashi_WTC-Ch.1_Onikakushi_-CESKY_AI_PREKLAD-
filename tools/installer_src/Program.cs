using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Reflection;
using System.Security.Cryptography;
using System.Text;
using System.Text.RegularExpressions;
using System.Threading.Tasks;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Documents;
using System.Windows.Media;
using System.Windows.Media.Effects;
using System.Windows.Media.Imaging;
using System.Windows.Shapes;
using Microsoft.Win32;
using WinForms = System.Windows.Forms;

namespace HigurashiCzInstaller
{
    public enum ModStatus
    {
        NoGame,
        NotInstalled,
        Incomplete,
        Installed
    }

    public class CheckResult
    {
        public bool GameFound;
        public ModStatus ModState;
        public string ModDetail;
        public string ModMissingReason;
        public bool CzechInstalled;
        public string CzechVersion;
        public bool ModMenuInstalled;
        public string CzechDetail;
        public bool BackupExists;
    }

    public class Program
    {
        [STAThread]
        public static void Main(string[] args)
        {
            string screenshotPath = null;
            string helpShotPath = null;
            for (int i = 0; i < args.Length - 1; i++)
            {
                if (args[i] == "--screenshot")
                    screenshotPath = args[i + 1];
                else if (args[i] == "--help-screenshot")
                    helpShotPath = args[i + 1];
            }

            var app = new Application();
            var win = new MainWindow(screenshotPath, helpShotPath);
            app.Run(win);
        }
    }

    public class MainWindow : Window
    {
        private const string VersionStr = "1.5.4";
        private const string AuthorStr = "bendr251";
        private const string ModUrl = "https://07th-mod.com";
        private const string MarkerFileName = "_cestina_cz_info.json";
        private const string BackupFolderName = "_backup_pred_cestinou";
        private const string OriginalDllSha256 = "EAAECAED730F6FBFED1D620E796543D2ED186D56245BC86B694797DE6E0A3B37";
        private static readonly string[] AllowedDllSha256 = new[]
        {
            OriginalDllSha256,                                                  // Original 07th-Mod DLL
            "2D467024782ACE13AFD1A3C74F80D733A9BBB0ADC381B52A42B1AF9FE0F4B06F", // CZ v1.2 DLL
            "A4178427692626DFB93C0AB4951BEC7D78B428211F9B68ABC6CD620571A33C26", // CZ v1.3 DLL
            "80380E9ABA841BFD1F3D04C64620BF31248FC7F3330D465E376289FD8DD1AB0A", // CZ v1.4 DLL
            "9BC07AA36378510D00D369F9C1366063B9E69ECDA2B75C3C51E192C856361925", // CZ v1.5 DLL
            "1874A6FE0C72A65AFBA69A9D00BCB8DA1482328A1F26E5148E1FB6CC9D7AC9F5", // CZ v1.5.3 DLL
            "E0837096A70CD7550DE4046C81FC4FB466DCBCE10981E825D1CC505E258FFDE1"  // CZ v1.5.4 DLL
        };

        private TextBox _txtPath;
        private Button _btnBrowse;
        private Button _btnInstall;
        private Button _btnUninstall;
        private CheckBox _chkModMenu;
        private TextBlock _lblStatusText;
        private TextBlock _lblPct;
        private ProgressBar _progressBar;
        private TextBox _txtLog;

        // Dynamic Rena portrait (changes expression on hover!)
        private Image _renaImg;
        private BitmapImage _renaNormal;
        private BitmapImage _renaHappy;
        private BitmapImage _renaSad;

        // 3 Live LED Status Indicators ("světýlka")
        private Ellipse _ledGame;
        private DropShadowEffect _glowGame;
        private TextBlock _lblGameTitle;
        private TextBlock _lblGameSub;

        private Ellipse _ledMod;
        private DropShadowEffect _glowMod;
        private TextBlock _lblModTitle;
        private TextBlock _lblModSub;

        private Ellipse _ledCz;
        private DropShadowEffect _glowCz;
        private TextBlock _lblCzTitle;
        private TextBlock _lblCzSub;

        // 5 Step Pills
        private Border[] _stepPills = new Border[5];
        private TextBlock[] _stepLabels = new TextBlock[5];

        private bool _busy = false;
        private int _currentStep = -1;
        private string _lastSyncedPath = null;
        private CheckResult _lastCheck = new CheckResult();
        private readonly string _screenshotPath;
        private readonly string _helpShotPath;

        private static Color C(string hex) { return (Color)ColorConverter.ConvertFromString(hex); }
        private static SolidColorBrush B(string hex) { return new SolidColorBrush(C(hex)); }

        public MainWindow(string screenshotPath = null, string helpShotPath = null)
        {
            _screenshotPath = screenshotPath;
            _helpShotPath = helpShotPath;
            Title = "Higurashi Ch.1 Onikakushi – Instalátor češtiny • by " + AuthorStr;
            Width = 940;
            Height = 776;
            ResizeMode = ResizeMode.CanMinimize;
            WindowStartupLocation = WindowStartupLocation.CenterScreen;
            Background = B("#141018");
            FontFamily = new FontFamily("Segoe UI");

            _renaNormal = LoadEmbeddedImage("rena_normal.png");
            _renaHappy = LoadEmbeddedImage("rena_happy.png");
            _renaSad = LoadEmbeddedImage("rena_sad.png");

            try
            {
                if (_renaNormal != null) Icon = _renaNormal;
            }
            catch { }

            Closing += (s, e) =>
            {
                if (_busy)
                {
                    e.Cancel = true;
                    MessageBox.Show(
                        "Probíhá instalace nebo odinstalace. Počkej prosím na její dokončení.",
                        "Akce probíhá", MessageBoxButton.OK, MessageBoxImage.Warning);
                }
            };

            BuildUI();

            string detected = AutoDetectGameFolder();
            if (!string.IsNullOrEmpty(detected))
            {
                _txtPath.Text = detected;
                AppendLog("Automaticky nalezena složka se hrou: " + detected);
            }
            else
            {
                AppendLog("Hra nebyla nalezena automaticky. Klikni na 'Procházet...' a vyber složku se hrou.");
                AppendLog("Tip: Steam -> pravý klik na hru -> Spravovat -> Procházet místní soubory.");
            }
            RefreshStatus();

            if (!string.IsNullOrEmpty(_screenshotPath) || !string.IsNullOrEmpty(_helpShotPath))
            {
                ContentRendered += (s, e) =>
                {
                    try
                    {
                        if (!string.IsNullOrEmpty(_screenshotPath))
                            SaveWindowScreenshot(this, _screenshotPath);
                        if (!string.IsNullOrEmpty(_helpShotPath))
                            ShowHelpDialog(_helpShotPath);
                    }
                    catch { }
                    Close();
                };
            }
        }

        private static void SaveWindowScreenshot(Window win, string path)
        {
            var rtb = new RenderTargetBitmap((int)win.ActualWidth, (int)win.ActualHeight, 96, 96, PixelFormats.Pbgra32);
            rtb.Render(win);
            var enc = new PngBitmapEncoder();
            enc.Frames.Add(BitmapFrame.Create(rtb));
            using (var fs = File.Create(path))
                enc.Save(fs);
        }

        private BitmapImage LoadEmbeddedImage(string resourceName)
        {
            var asm = Assembly.GetExecutingAssembly();
            using (var stream = asm.GetManifestResourceStream(resourceName))
            {
                if (stream == null) return null;
                var bmp = new BitmapImage();
                bmp.BeginInit();
                bmp.CacheOption = BitmapCacheOption.OnLoad;
                bmp.StreamSource = stream;
                bmp.EndInit();
                bmp.Freeze();
                return bmp;
            }
        }

        private void SetRenaExpression(BitmapImage expr)
        {
            if (_renaImg != null && expr != null)
                _renaImg.Source = expr;
        }

        private void BuildUI()
        {
            var rootGrid = new Grid();
            rootGrid.RowDefinitions.Add(new RowDefinition { Height = new GridLength(270) });
            rootGrid.RowDefinitions.Add(new RowDefinition { Height = new GridLength(1, GridUnitType.Star) });
            rootGrid.RowDefinitions.Add(new RowDefinition { Height = new GridLength(32) });

            // ==================== HERO BANNER ====================
            var bannerGrid = new Grid { ClipToBounds = true };
            var bannerBmp = LoadEmbeddedImage("banner.png");
            if (bannerBmp != null)
            {
                bannerGrid.Children.Add(new Image
                {
                    Source = bannerBmp,
                    Stretch = Stretch.UniformToFill,
                    VerticalAlignment = VerticalAlignment.Top
                });
            }

            // Top-left author pill: by bendr251
            var authorBadge = new Border
            {
                Background = new LinearGradientBrush(C("#D12838"), C("#9B1927"), 0),
                BorderBrush = B("#FF6B78"),
                BorderThickness = new Thickness(1),
                CornerRadius = new CornerRadius(7),
                Padding = new Thickness(14, 6, 14, 6),
                HorizontalAlignment = HorizontalAlignment.Left,
                VerticalAlignment = VerticalAlignment.Top,
                Margin = new Thickness(16, 14, 0, 0),
                Effect = new DropShadowEffect { Color = Colors.Black, BlurRadius = 10, ShadowDepth = 2, Opacity = 0.65 }
            };
            authorBadge.Child = new TextBlock
            {
                Text = "✦  by " + AuthorStr,
                Foreground = Brushes.White,
                FontWeight = FontWeights.Bold,
                FontSize = 13
            };
            bannerGrid.Children.Add(authorBadge);

            // Top-right badge + Help button
            var topRightPanel = new StackPanel
            {
                Orientation = Orientation.Horizontal,
                HorizontalAlignment = HorizontalAlignment.Right,
                VerticalAlignment = VerticalAlignment.Top,
                Margin = new Thickness(0, 14, 16, 0)
            };
            var verBadge = new Border
            {
                Background = new SolidColorBrush(Color.FromArgb(215, 22, 16, 28)),
                BorderBrush = B("#6B2A38"),
                BorderThickness = new Thickness(1),
                CornerRadius = new CornerRadius(7),
                Padding = new Thickness(12, 6, 12, 6),
                Margin = new Thickness(0, 0, 8, 0)
            };
            verBadge.Child = new TextBlock
            {
                Text = "07th-Mod Edition  •  v" + VersionStr,
                Foreground = B("#F2DCE0"),
                FontWeight = FontWeights.SemiBold,
                FontSize = 12
            };
            topRightPanel.Children.Add(verBadge);

            var btnHelp = MakeStyledButton("? Nápověda", "#2A1E2E", "#3B283E", "#6B2A38", 12, 92, 30);
            btnHelp.Click += (s, e) => ShowHelpDialog();
            topRightPanel.Children.Add(btnHelp);

            bannerGrid.Children.Add(topRightPanel);
            Grid.SetRow(bannerGrid, 0);
            rootGrid.Children.Add(bannerGrid);

            // ==================== MAIN DARK CARD ====================
            var outerCard = new Border
            {
                Background = B("#1B1522"),
                BorderBrush = B("#472634"),
                BorderThickness = new Thickness(1),
                CornerRadius = new CornerRadius(12),
                Margin = new Thickness(18, -16, 18, 6),
                Effect = new DropShadowEffect { Color = Colors.Black, BlurRadius = 22, ShadowDepth = 4, Opacity = 0.7 }
            };

            var cardGrid = new Grid();
            cardGrid.RowDefinitions.Add(new RowDefinition { Height = new GridLength(3) });
            cardGrid.RowDefinitions.Add(new RowDefinition { Height = new GridLength(1, GridUnitType.Star) });

            var accentBar = new Border
            {
                CornerRadius = new CornerRadius(12, 12, 0, 0),
                Background = new LinearGradientBrush(
                    new GradientStopCollection
                    {
                        new GradientStop(C("#D92638"), 0.0),
                        new GradientStop(C("#F08A3C"), 0.5),
                        new GradientStop(C("#C41E30"), 1.0)
                    }, 0)
            };
            Grid.SetRow(accentBar, 0);
            cardGrid.Children.Add(accentBar);

            var bodyStack = new StackPanel { Margin = new Thickness(20, 14, 20, 14) };
            Grid.SetRow(bodyStack, 1);
            cardGrid.Children.Add(bodyStack);

            // --- 1. GAME FOLDER ROW ---
            var lblPath = new TextBlock
            {
                Text = "▸  Složka se hrou Higurashi When They Cry   (Steam / MangaGamer / GOG)",
                Foreground = B("#F5E6EA"),
                FontWeight = FontWeights.SemiBold,
                FontSize = 13,
                Margin = new Thickness(0, 0, 0, 7)
            };
            bodyStack.Children.Add(lblPath);

            var pathGrid = new Grid { Margin = new Thickness(0, 0, 0, 12) };
            pathGrid.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(1, GridUnitType.Star) });
            pathGrid.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(12) });
            pathGrid.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(136) });

            _txtPath = new TextBox
            {
                Height = 36,
                Background = B("#120D17"),
                Foreground = B("#F5EEF0"),
                CaretBrush = Brushes.White,
                BorderBrush = B("#5A2E3F"),
                BorderThickness = new Thickness(1),
                Padding = new Thickness(10, 7, 10, 6),
                FontSize = 13,
                VerticalContentAlignment = VerticalAlignment.Center
            };
            _txtPath.TextChanged += (s, e) => RefreshStatus();
            Grid.SetColumn(_txtPath, 0);
            pathGrid.Children.Add(_txtPath);

            _btnBrowse = MakeStyledButton("Procházet...", "#3B2234", "#542C44", "#8C3B54", 13, 136, 36);
            _btnBrowse.Click += OnBrowseClick;
            Grid.SetColumn(_btnBrowse, 2);
            pathGrid.Children.Add(_btnBrowse);
            bodyStack.Children.Add(pathGrid);

            // --- 2. LIVE STATUS LED CARDS ("SVĚTÝLKA") ---
            var ledGrid = new Grid { Margin = new Thickness(0, 0, 0, 10) };
            ledGrid.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(1, GridUnitType.Star) });
            ledGrid.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(10) });
            ledGrid.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(1, GridUnitType.Star) });
            ledGrid.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(10) });
            ledGrid.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(1, GridUnitType.Star) });

            var cardGame = CreateLedCard("Hra Onikakushi", "Kontroluji...", out _ledGame, out _glowGame, out _lblGameTitle, out _lblGameSub);
            Grid.SetColumn(cardGame, 0);
            ledGrid.Children.Add(cardGame);

            var cardMod = CreateLedCard("07th-Mod (vyžadováno)", "Kontroluji...", out _ledMod, out _glowMod, out _lblModTitle, out _lblModSub);
            Grid.SetColumn(cardMod, 2);
            ledGrid.Children.Add(cardMod);

            var cardCz = CreateLedCard("Stav češtiny", "Kontroluji...", out _ledCz, out _glowCz, out _lblCzTitle, out _lblCzSub);
            Grid.SetColumn(cardCz, 4);
            ledGrid.Children.Add(cardCz);

            bodyStack.Children.Add(ledGrid);

            // --- 3. TRANSPARENT RENA PORTRAIT + ACTION BUTTONS (NO CHECKBOXES!) ---
            var actionGrid = new Grid { Margin = new Thickness(0, 0, 0, 10) };
            actionGrid.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(116) });
            actionGrid.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(14) });
            actionGrid.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(1, GridUnitType.Star) });

            _renaImg = new Image
            {
                Source = _renaNormal,
                Width = 108,
                Height = 116,
                Stretch = Stretch.Uniform,
                VerticalAlignment = VerticalAlignment.Bottom,
                HorizontalAlignment = HorizontalAlignment.Center,
                Effect = new DropShadowEffect { Color = Colors.Black, BlurRadius = 12, ShadowDepth = 2, Opacity = 0.65 }
            };
            Grid.SetColumn(_renaImg, 0);
            actionGrid.Children.Add(_renaImg);

            var rightActions = new StackPanel { VerticalAlignment = VerticalAlignment.Center };
            Grid.SetColumn(rightActions, 2);
            actionGrid.Children.Add(rightActions);

            var btnRow = new StackPanel { Orientation = Orientation.Horizontal, Margin = new Thickness(0, 2, 0, 8) };

            _btnInstall = MakeGradientButton("✦  Nainstalovat češtinu", "#DF293B", "#A61B2B", "#FF5C6C", 15, 360, 46);
            _btnInstall.Margin = new Thickness(0, 0, 14, 0);
            _btnInstall.Click += OnInstallClick;
            _btnInstall.MouseEnter += (s, e) => { if (!_busy) SetRenaExpression(_renaHappy); };
            _btnInstall.MouseLeave += (s, e) => { if (!_busy) SetRenaExpression(_renaNormal); };
            btnRow.Children.Add(_btnInstall);

            // Wrap uninstall button in a transparent Border so hover sad expression works even when button is disabled!
            var uninstallWrap = new Border { Background = Brushes.Transparent };
            uninstallWrap.MouseEnter += (s, e) => { if (!_busy) SetRenaExpression(_renaSad); };
            uninstallWrap.MouseLeave += (s, e) => { if (!_busy) SetRenaExpression(_renaNormal); };

            _btnUninstall = MakeStyledButton("↺  Odinstalovat (originál)", "#2E2036", "#452D52", "#6A4678", 14, 250, 46);
            _btnUninstall.Click += OnUninstallClick;
            uninstallWrap.Child = _btnUninstall;
            btnRow.Children.Add(uninstallWrap);

            rightActions.Children.Add(btnRow);

            // Optional bonus checkbox for 07th-Mod F10 menu translation (with automatic SHA-256 version safety check)
            _chkModMenu = new CheckBox
            {
                Content = "Přeložit také F10 menu 07th-Modu (volitelné – při jiné verzi módu se bezpečně přeskočí)",
                IsChecked = false,
                Foreground = B("#E3D2DA"),
                FontSize = 12,
                Margin = new Thickness(0, 0, 0, 6),
                VerticalContentAlignment = VerticalAlignment.Center
            };
            rightActions.Children.Add(_chkModMenu);

            // Clean, friendly feature summary line (no technical Omake/vm00 jargon)
            rightActions.Children.Add(new TextBlock
            {
                Text = "15 895 řetězců  •  Celý příběh, 20 Tipů a bonusová část  •  České menu, UI a grafika  •  Automatická záloha",
                Foreground = B("#B297A5"),
                FontSize = 11.5
            });

            bodyStack.Children.Add(actionGrid);

            // --- 4. 5 STEP PROGRESS PILLS ---
            var stepsGrid = new Grid { Margin = new Thickness(0, 0, 0, 10) };
            string[] stepTitles = { "1. Kontrola & Záloha", "2. České texty", "3. Tipy & Grafika", "4. Menu & UI", "5. Kompilace" };
            for (int i = 0; i < 5; i++)
            {
                if (i > 0) stepsGrid.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(8) });
                stepsGrid.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(1, GridUnitType.Star) });

                var tb = new TextBlock
                {
                    Text = stepTitles[i],
                    Foreground = B("#B89FAA"),
                    FontSize = 11.5,
                    FontWeight = FontWeights.SemiBold,
                    HorizontalAlignment = HorizontalAlignment.Center,
                    VerticalAlignment = VerticalAlignment.Center
                };
                var pill = new Border
                {
                    Background = B("#23192B"),
                    BorderBrush = B("#472C3D"),
                    BorderThickness = new Thickness(1),
                    CornerRadius = new CornerRadius(6),
                    Height = 29,
                    Child = tb
                };
                _stepPills[i] = pill;
                _stepLabels[i] = tb;
                Grid.SetColumn(pill, i * 2);
                stepsGrid.Children.Add(pill);
            }
            bodyStack.Children.Add(stepsGrid);

            // --- 5. PROGRESS BAR + STATUS ---
            var progHeader = new Grid { Margin = new Thickness(0, 0, 0, 4) };
            _lblStatusText = new TextBlock
            {
                Text = "Připraveno k instalaci.",
                Foreground = B("#F0E4E8"),
                FontWeight = FontWeights.SemiBold,
                FontSize = 12,
                HorizontalAlignment = HorizontalAlignment.Left
            };
            _lblPct = new TextBlock
            {
                Text = "0 %",
                Foreground = B("#F26674"),
                FontWeight = FontWeights.Bold,
                FontSize = 12,
                HorizontalAlignment = HorizontalAlignment.Right
            };
            progHeader.Children.Add(_lblStatusText);
            progHeader.Children.Add(_lblPct);
            bodyStack.Children.Add(progHeader);

            _progressBar = new ProgressBar
            {
                Height = 10,
                Minimum = 0,
                Maximum = 100,
                Value = 0,
                Background = B("#120D17"),
                Foreground = new LinearGradientBrush(C("#E02A3C"), C("#F08A3C"), 0),
                BorderBrush = B("#4A2838"),
                BorderThickness = new Thickness(1),
                Margin = new Thickness(0, 0, 0, 10)
            };
            bodyStack.Children.Add(_progressBar);

            // --- 6. LOG CONSOLE ---
            _txtLog = new TextBox
            {
                Height = 84,
                IsReadOnly = true,
                TextWrapping = TextWrapping.Wrap,
                VerticalScrollBarVisibility = ScrollBarVisibility.Auto,
                Background = B("#100B14"),
                Foreground = B("#D5C4CC"),
                BorderBrush = B("#442636"),
                BorderThickness = new Thickness(1),
                FontFamily = new FontFamily("Consolas"),
                FontSize = 11.5,
                Padding = new Thickness(8, 6, 8, 6)
            };
            bodyStack.Children.Add(_txtLog);

            outerCard.Child = cardGrid;
            Grid.SetRow(outerCard, 1);
            rootGrid.Children.Add(outerCard);

            // ==================== FOOTER ====================
            var footerGrid = new Grid { Margin = new Thickness(20, 0, 20, 4) };
            footerGrid.Children.Add(new TextBlock
            {
                Text = "✦  Higurashi When They Cry Hou – Ch.1 Onikakushi  •  by " + AuthorStr,
                Foreground = B("#B99AA8"),
                FontSize = 11.5,
                VerticalAlignment = VerticalAlignment.Center,
                HorizontalAlignment = HorizontalAlignment.Left
            });
            footerGrid.Children.Add(new TextBlock
            {
                Text = "v" + VersionStr + "  •  Steam / GOG / MangaGamer  •  Vyžaduje 07th-Mod",
                Foreground = B("#8A7280"),
                FontSize = 11.5,
                VerticalAlignment = VerticalAlignment.Center,
                HorizontalAlignment = HorizontalAlignment.Right
            });
            Grid.SetRow(footerGrid, 2);
            rootGrid.Children.Add(footerGrid);

            Content = rootGrid;
        }

        private Border CreateLedCard(string title, string sub, out Ellipse led, out DropShadowEffect glow, out TextBlock lblTitle, out TextBlock lblSub)
        {
            glow = new DropShadowEffect { Color = C("#888888"), BlurRadius = 10, ShadowDepth = 0, Opacity = 0.9 };
            led = new Ellipse
            {
                Width = 14,
                Height = 14,
                Fill = B("#7A7080"),
                Stroke = B("#FFFFFF"),
                StrokeThickness = 1.2,
                VerticalAlignment = VerticalAlignment.Center,
                Margin = new Thickness(0, 0, 10, 0),
                Effect = glow
            };

            lblTitle = new TextBlock
            {
                Text = title,
                Foreground = B("#F5E8EC"),
                FontWeight = FontWeights.Bold,
                FontSize = 12
            };
            lblSub = new TextBlock
            {
                Text = sub,
                Foreground = B("#BBA5B0"),
                FontSize = 11,
                TextTrimming = TextTrimming.CharacterEllipsis
            };

            var txtStack = new StackPanel { VerticalAlignment = VerticalAlignment.Center };
            txtStack.Children.Add(lblTitle);
            txtStack.Children.Add(lblSub);

            var row = new Grid();
            row.ColumnDefinitions.Add(new ColumnDefinition { Width = GridLength.Auto });
            row.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(1, GridUnitType.Star) });
            Grid.SetColumn(led, 0);
            Grid.SetColumn(txtStack, 1);
            row.Children.Add(led);
            row.Children.Add(txtStack);

            return new Border
            {
                Background = B("#15101C"),
                BorderBrush = B("#402434"),
                BorderThickness = new Thickness(1),
                CornerRadius = new CornerRadius(8),
                Padding = new Thickness(12, 8, 12, 8),
                Child = row
            };
        }

        private void SetLed(Ellipse led, DropShadowEffect glow, TextBlock lblSub, string hexColor, string subText, string subHex)
        {
            var col = C(hexColor);
            led.Fill = new SolidColorBrush(col);
            glow.Color = col;
            lblSub.Text = subText;
            lblSub.Foreground = B(subHex);
        }

        private void SetStepState(int idx, int state)
        {
            if (idx < 0 || idx >= 5) return;
            if (state == 1) _currentStep = idx;
            if (state == 0)
            {
                _stepPills[idx].Background = B("#23192B");
                _stepPills[idx].BorderBrush = B("#472C3D");
                _stepLabels[idx].Foreground = B("#B89FAA");
            }
            else if (state == 1)
            {
                _stepPills[idx].Background = B("#591C2B");
                _stepPills[idx].BorderBrush = B("#EE4455");
                _stepLabels[idx].Foreground = Brushes.White;
            }
            else if (state == 2)
            {
                _stepPills[idx].Background = B("#173B2A");
                _stepPills[idx].BorderBrush = B("#2EE87A");
                _stepLabels[idx].Foreground = B("#B8FAD2");
            }
            else
            {
                _stepPills[idx].Background = B("#4A141C");
                _stepPills[idx].BorderBrush = B("#FF3B4E");
                _stepLabels[idx].Foreground = B("#FFC0C8");
            }
        }

        private Button MakeStyledButton(string text, string bgHex, string hoverHex, string borderHex, double fontSize, double w, double h)
        {
            return new Button
            {
                Content = text,
                Width = w,
                Height = h,
                FontSize = fontSize,
                FontWeight = FontWeights.SemiBold,
                Foreground = Brushes.White,
                Cursor = System.Windows.Input.Cursors.Hand,
                Template = CreateRoundedButtonTemplate(B(bgHex), B(hoverHex), B(borderHex))
            };
        }

        private Button MakeGradientButton(string text, string topHex, string botHex, string borderHex, double fontSize, double w, double h)
        {
            var normalBrush = new LinearGradientBrush(C(topHex), C(botHex), 90);
            var hoverBrush = new LinearGradientBrush(C("#F23548"), C("#BE2032"), 90);
            return new Button
            {
                Content = text,
                Width = w,
                Height = h,
                FontSize = fontSize,
                FontWeight = FontWeights.Bold,
                Foreground = Brushes.White,
                Cursor = System.Windows.Input.Cursors.Hand,
                Template = CreateRoundedButtonTemplate(normalBrush, hoverBrush, B(borderHex))
            };
        }

        private ControlTemplate CreateRoundedButtonTemplate(Brush normalBg, Brush hoverBg, Brush borderBrush)
        {
            var tpl = new ControlTemplate(typeof(Button));
            var bdFactory = new FrameworkElementFactory(typeof(Border));
            bdFactory.Name = "bd";
            bdFactory.SetValue(Border.BackgroundProperty, normalBg);
            bdFactory.SetValue(Border.BorderBrushProperty, borderBrush);
            bdFactory.SetValue(Border.BorderThicknessProperty, new Thickness(1));
            bdFactory.SetValue(Border.CornerRadiusProperty, new CornerRadius(7));

            var cpFactory = new FrameworkElementFactory(typeof(ContentPresenter));
            cpFactory.SetValue(ContentPresenter.HorizontalAlignmentProperty, HorizontalAlignment.Center);
            cpFactory.SetValue(ContentPresenter.VerticalAlignmentProperty, VerticalAlignment.Center);
            bdFactory.AppendChild(cpFactory);
            tpl.VisualTree = bdFactory;

            var tHover = new Trigger { Property = UIElement.IsMouseOverProperty, Value = true };
            tHover.Setters.Add(new Setter(Border.BackgroundProperty, hoverBg, "bd"));
            tpl.Triggers.Add(tHover);

            var tDis = new Trigger { Property = UIElement.IsEnabledProperty, Value = false };
            tDis.Setters.Add(new Setter(UIElement.OpacityProperty, 0.45, "bd"));
            tpl.Triggers.Add(tDis);

            return tpl;
        }

        private string AutoDetectGameFolder()
        {
            var candidates = new List<string>
            {
                @"C:\Program Files (x86)\Steam\steamapps\common\Higurashi When They Cry",
                @"C:\Program Files\Steam\steamapps\common\Higurashi When They Cry",
                @"D:\SteamLibrary\steamapps\common\Higurashi When They Cry",
                @"E:\SteamLibrary\steamapps\common\Higurashi When They Cry"
            };

            // Read Steam install path & libraryfolders.vdf so custom Steam libraries are found automatically
            try
            {
                var steamRoots = new List<string>();
                string reg1 = Registry.GetValue(@"HKEY_CURRENT_USER\Software\Valve\Steam", "SteamPath", null) as string;
                string reg2 = Registry.GetValue(@"HKEY_LOCAL_MACHINE\SOFTWARE\WOW6432Node\Valve\Steam", "InstallPath", null) as string;
                string reg3 = Registry.GetValue(@"HKEY_LOCAL_MACHINE\SOFTWARE\Valve\Steam", "InstallPath", null) as string;
                foreach (var r in new[] { reg1, reg2, reg3 })
                {
                    if (!string.IsNullOrWhiteSpace(r))
                        steamRoots.Add(r.Replace('/', System.IO.Path.DirectorySeparatorChar));
                }

                foreach (var sr in steamRoots.Distinct(StringComparer.OrdinalIgnoreCase))
                {
                    candidates.Add(System.IO.Path.Combine(sr, @"steamapps\common\Higurashi When They Cry"));
                    string vdfPath = System.IO.Path.Combine(sr, @"steamapps\libraryfolders.vdf");
                    if (File.Exists(vdfPath))
                    {
                        string vdf = File.ReadAllText(vdfPath, Encoding.UTF8);
                        foreach (Match m in Regex.Matches(vdf, "\"path\"\\s+\"([^\"]+)\""))
                        {
                            string libPath = m.Groups[1].Value.Replace(@"\\", @"\");
                            candidates.Add(System.IO.Path.Combine(libPath, @"steamapps\common\Higurashi When They Cry"));
                        }
                    }
                }
            }
            catch { }

            try
            {
                foreach (var drv in DriveInfo.GetDrives())
                {
                    if (drv.IsReady && drv.DriveType == DriveType.Fixed)
                    {
                        candidates.Add(System.IO.Path.Combine(drv.RootDirectory.FullName, @"SteamLibrary\steamapps\common\Higurashi When They Cry"));
                        candidates.Add(System.IO.Path.Combine(drv.RootDirectory.FullName, @"Steam\steamapps\common\Higurashi When They Cry"));
                        candidates.Add(System.IO.Path.Combine(drv.RootDirectory.FullName, @"Games\Higurashi When They Cry"));
                        candidates.Add(System.IO.Path.Combine(drv.RootDirectory.FullName, @"Hry\Higurashi When They Cry"));
                    }
                }
            }
            catch { }

            foreach (var c in candidates.Distinct(StringComparer.OrdinalIgnoreCase))
            {
                try
                {
                    if (File.Exists(System.IO.Path.Combine(c, "HigurashiEp01.exe")))
                        return c;
                }
                catch { }
            }
            return "";
        }

        private static bool IsBackupValid(string bakDir)
        {
            try
            {
                return Directory.Exists(bakDir) && Directory.Exists(System.IO.Path.Combine(bakDir, "Update"));
            }
            catch
            {
                return false;
            }
        }

        private CheckResult InspectGameFolder(string dir)
        {
            var res = new CheckResult();
            bool dirExists = false;
            try
            {
                dirExists = !string.IsNullOrWhiteSpace(dir) && Directory.Exists(dir);
            }
            catch
            {
                dirExists = false;
            }

            if (!dirExists)
            {
                res.GameFound = false;
                res.ModState = ModStatus.NoGame;
                res.ModDetail = "Nejprve vyber složku se hrou";
                res.ModMissingReason = "Zvolená složka neexistuje.";
                res.CzechInstalled = false;
                res.CzechDetail = "Nezjištěno";
                return res;
            }

            string exePath = System.IO.Path.Combine(dir, "HigurashiEp01.exe");
            string dataDir = System.IO.Path.Combine(dir, "HigurashiEp01_Data");
            if (!File.Exists(exePath) || !Directory.Exists(dataDir))
            {
                res.GameFound = false;
                res.ModState = ModStatus.NoGame;
                res.ModDetail = "Chybí HigurashiEp01.exe";
                res.ModMissingReason = "Ve vybrané složce není hra HigurashiEp01.exe.";
                res.CzechInstalled = false;
                res.CzechDetail = "Nezjištěno";
                return res;
            }
            res.GameFound = true;

            string saDir = System.IO.Path.Combine(dataDir, "StreamingAssets");
            string updDir = System.IO.Path.Combine(saDir, "Update");
            string voiceDir = System.IO.Path.Combine(saDir, "voice");
            string cgDir = System.IO.Path.Combine(saDir, "CG");
            string verJson = System.IO.Path.Combine(dir, "installedVersionData.json");

            bool hasInit = File.Exists(System.IO.Path.Combine(updDir, "init.txt"));
            bool hasOnik1 = File.Exists(System.IO.Path.Combine(updDir, "onik_001.txt"));
            bool hasVoice = false;
            try
            {
                hasVoice = Directory.Exists(voiceDir) && Directory.EnumerateFileSystemEntries(voiceDir).Any();
            }
            catch
            {
                hasVoice = false;
            }
            bool hasCg = Directory.Exists(cgDir);
            bool hasVerJson = File.Exists(verJson);

            string scriptVer = null;
            if (hasVerJson)
            {
                try
                {
                    string vj = File.ReadAllText(verJson, Encoding.UTF8);
                    var m = Regex.Match(vj, "\"id\"\\s*:\\s*\"script\"\\s*,\\s*\"version\"\\s*:\\s*\"([^\"]+)\"");
                    if (m.Success) scriptVer = m.Groups[1].Value;
                }
                catch { }
            }

            if (hasInit && hasOnik1 && hasVoice && hasCg)
            {
                res.ModState = ModStatus.Installed;
                res.ModDetail = !string.IsNullOrEmpty(scriptVer)
                    ? "Správně nainstalován (v" + scriptVer + ")"
                    : "Správně nainstalován (dabing + skripty)";
            }
            else if (hasInit || hasOnik1 || hasVoice || hasVerJson)
            {
                var missing = new List<string>();
                if (!hasInit || !hasOnik1) missing.Add("skripty (Update)");
                if (!hasVoice) missing.Add("japonský dabing (voice)");
                if (!hasCg) missing.Add("grafika (CG)");
                res.ModState = ModStatus.Incomplete;
                res.ModDetail = "Neúplný! Chybí: " + string.Join(", ", missing);
                res.ModMissingReason = "07th-Mod není kompletně nainstalován. Chybí: " + string.Join(", ", missing) + ".";
            }
            else
            {
                res.ModState = ModStatus.NotInstalled;
                res.ModDetail = "NENÍ nainstalován (povinné!)";
                res.ModMissingReason = "Ve složce se hrou nebyl nalezen 07th-Mod (chybí StreamingAssets\\Update a složka voice).";
            }

            string markerPath = System.IO.Path.Combine(dataDir, MarkerFileName);
            string flowPath = System.IO.Path.Combine(updDir, "flow.txt");
            if (File.Exists(markerPath))
            {
                res.CzechInstalled = true;
                string ver = null;
                try
                {
                    string mj = File.ReadAllText(markerPath, Encoding.UTF8);
                    var m = Regex.Match(mj, "\"version\"\\s*:\\s*\"([^\"]+)\"");
                    if (m.Success) ver = m.Groups[1].Value;
                    var mm = Regex.Match(mj, "\"modMenuCz\"\\s*:\\s*(true|false)", RegexOptions.IgnoreCase);
                    if (mm.Success) res.ModMenuInstalled = mm.Groups[1].Value.Equals("true", StringComparison.OrdinalIgnoreCase);
                }
                catch { }
                res.CzechVersion = ver;
                res.CzechDetail = !string.IsNullOrEmpty(ver)
                    ? "Nainstalována (v" + ver + " • by " + AuthorStr + ")"
                    : "Nainstalována (by " + AuthorStr + ")";
            }
            else if (File.Exists(flowPath))
            {
                try
                {
                    string flowTxt = File.ReadAllText(flowPath, Encoding.UTF8);
                    if (flowTxt.Contains("Konec 1. kapitoly"))
                    {
                        res.CzechInstalled = true;
                        res.CzechDetail = "Nainstalována (detekováno ve skriptech)";
                    }
                    else
                    {
                        res.CzechInstalled = false;
                        res.CzechDetail = "Zatím nenainstalována";
                    }
                }
                catch
                {
                    res.CzechInstalled = false;
                    res.CzechDetail = "Zatím nenainstalována";
                }
            }
            else
            {
                res.CzechInstalled = false;
                res.CzechDetail = "Zatím nenainstalována";
            }

            res.BackupExists = IsBackupValid(System.IO.Path.Combine(dataDir, BackupFolderName));
            return res;
        }

        private static int CompareVersions(string installedVer, string targetVer)
        {
            if (string.IsNullOrWhiteSpace(installedVer)) return -1;
            Version v1, v2;
            if (Version.TryParse(installedVer.Trim(), out v1) && Version.TryParse(targetVer.Trim(), out v2))
                return v1.CompareTo(v2);
            return string.Compare(installedVer.Trim(), targetVer.Trim(), StringComparison.OrdinalIgnoreCase);
        }

        private void RefreshStatus()
        {
            if (_txtPath == null) return;
            string curPath = _txtPath.Text.Trim();
            _lastCheck = InspectGameFolder(curPath);

            if (_lastCheck.GameFound)
                SetLed(_ledGame, _glowGame, _lblGameSub, "#2EE87A", "Nalezena (HigurashiEp01.exe)", "#9CF5BE");
            else
                SetLed(_ledGame, _glowGame, _lblGameSub, "#FF3B4E", "Nenalezena ve zvolené složce", "#FF9BA6");

            if (_lastCheck.ModState == ModStatus.Installed)
                SetLed(_ledMod, _glowMod, _lblModSub, "#2EE87A", _lastCheck.ModDetail, "#9CF5BE");
            else if (_lastCheck.ModState == ModStatus.Incomplete)
                SetLed(_ledMod, _glowMod, _lblModSub, "#F5B041", _lastCheck.ModDetail, "#FCD796");
            else if (_lastCheck.ModState == ModStatus.NotInstalled)
                SetLed(_ledMod, _glowMod, _lblModSub, "#FF3B4E", _lastCheck.ModDetail, "#FF9BA6");
            else
                SetLed(_ledMod, _glowMod, _lblModSub, "#7A7080", _lastCheck.ModDetail, "#A698A2");

            if (_lastCheck.CzechInstalled)
            {
                int cmp = CompareVersions(_lastCheck.CzechVersion, VersionStr);
                if (cmp < 0)
                {
                    if (!string.IsNullOrEmpty(_lastCheck.CzechVersion))
                    {
                        SetLed(_ledCz, _glowCz, _lblCzSub, "#F5B041", "Starší verze v" + _lastCheck.CzechVersion + " (nová v" + VersionStr + ")", "#FCD796");
                        _btnInstall.Content = "✦  Aktualizovat češtinu (v" + _lastCheck.CzechVersion + " → v" + VersionStr + ")";
                    }
                    else
                    {
                        SetLed(_ledCz, _glowCz, _lblCzSub, "#F5B041", _lastCheck.CzechDetail, "#FCD796");
                        _btnInstall.Content = "✦  Aktualizovat češtinu (→ v" + VersionStr + ")";
                    }
                }
                else
                {
                    SetLed(_ledCz, _glowCz, _lblCzSub, "#2EE87A", _lastCheck.CzechDetail, "#9CF5BE");
                    _btnInstall.Content = "✦  Přeinstalovat češtinu";
                }
            }
            else
            {
                SetLed(_ledCz, _glowCz, _lblCzSub, "#7A7080", _lastCheck.CzechDetail, "#B8A6B0");
                _btnInstall.Content = "✦  Nainstalovat češtinu";
            }

            // Sync F10 Mod Menu opt-in to the selected folder's state (checked only if already installed there)
            if (!_busy && !string.Equals(_lastSyncedPath, curPath, StringComparison.OrdinalIgnoreCase))
            {
                _lastSyncedPath = curPath;
                _chkModMenu.IsChecked = _lastCheck.CzechInstalled && _lastCheck.ModMenuInstalled;
            }

            if (!_busy)
            {
                _btnUninstall.IsEnabled = _lastCheck.GameFound && _lastCheck.BackupExists;
            }
        }

        private void OnBrowseClick(object sender, RoutedEventArgs e)
        {
            using (var dlg = new WinForms.FolderBrowserDialog())
            {
                dlg.Description = "Vyber složku se hrou Higurashi When They Cry (obsahující HigurashiEp01.exe)";
                if (Directory.Exists(_txtPath.Text.Trim()))
                    dlg.SelectedPath = _txtPath.Text.Trim();
                if (dlg.ShowDialog() == WinForms.DialogResult.OK)
                {
                    _txtPath.Text = dlg.SelectedPath;
                    AppendLog("Zvolena složka: " + dlg.SelectedPath);
                }
            }
        }

        private static bool IsGameRunning()
        {
            try
            {
                return Process.GetProcessesByName("HigurashiEp01").Length > 0;
            }
            catch
            {
                return false;
            }
        }

        private static bool CanWriteToDirectory(string dir)
        {
            try
            {
                string testFile = System.IO.Path.Combine(dir, ".cz_write_test_" + Guid.NewGuid().ToString("N") + ".tmp");
                using (File.Create(testFile)) { }
                File.Delete(testFile);
                return true;
            }
            catch (UnauthorizedAccessException)
            {
                return false;
            }
            catch
            {
                return false;
            }
        }

        private bool EnsureCanModifyGame(string dataDir)
        {
            if (IsGameRunning())
            {
                SetRenaExpression(_renaSad);
                AppendLog("[CHYBA] Akce zrušena: Hra HigurashiEp01.exe právě běží.");
                MessageBox.Show(
                    "Hra Higurashi When They Cry (HigurashiEp01.exe) právě běží!\n\nZavři prosím nejprve hru a poté akci opakuj.",
                    "Hra je spuštěná", MessageBoxButton.OK, MessageBoxImage.Warning);
                SetRenaExpression(_renaNormal);
                return false;
            }

            if (!CanWriteToDirectory(dataDir))
            {
                SetRenaExpression(_renaSad);
                AppendLog("[CHYBA] Nedostatečná oprávnění pro zápis do: " + dataDir);
                var ans = MessageBox.Show(
                    "Instalátor nemá oprávnění zapisovat do složky se hrou (pravděpodobně je v Program Files).\n\nChceš instalátor automaticky restartovat jako správce?",
                    "Vyžadována práva správce", MessageBoxButton.YesNo, MessageBoxImage.Warning);
                if (ans == MessageBoxResult.Yes)
                {
                    try
                    {
                        var exe = Assembly.GetExecutingAssembly().Location;
                        Process.Start(new ProcessStartInfo(exe) { UseShellExecute = true, Verb = "runas" });
                        Close();
                    }
                    catch (Exception ex)
                    {
                        AppendLog("[CHYBA] Nepodařilo se spustit jako správce: " + ex.Message);
                    }
                }
                SetRenaExpression(_renaNormal);
                return false;
            }
            return true;
        }

        private async void OnInstallClick(object sender, RoutedEventArgs e)
        {
            if (_busy) return;
            string gameDir = _txtPath.Text.Trim();
            RefreshStatus();

            if (!_lastCheck.GameFound)
            {
                SetRenaExpression(_renaSad);
                AppendLog("[CHYBA] Instalace zrušena: Ve zvolené složce nebyl nalezen soubor HigurashiEp01.exe.");
                MessageBox.Show(
                    "Instalace byla zrušena!\n\nVe zvolené složce nebyla nalezena hra Higurashi When They Cry (chybí soubor HigurashiEp01.exe).\n\nKlikni na 'Procházet...' a vyber správnou složku se hrou.",
                    "Hra nenalezena", MessageBoxButton.OK, MessageBoxImage.Error);
                SetRenaExpression(_renaNormal);
                return;
            }

            if (_lastCheck.ModState != ModStatus.Installed)
            {
                SetStepState(0, 3);
                SetRenaExpression(_renaSad);
                AppendLog("[CHYBA] Instalace ZRUŠENA: " + _lastCheck.ModMissingReason);
                ShowMissingModDialog(_lastCheck.ModMissingReason);
                SetRenaExpression(_renaNormal);
                return;
            }

            string dataDir = System.IO.Path.Combine(gameDir, "HigurashiEp01_Data");
            if (!EnsureCanModifyGame(dataDir))
                return;

            bool installModMenu = _chkModMenu.IsChecked == true;
            SetBusy(true);
            _currentStep = -1;
            SetRenaExpression(_renaHappy);
            for (int i = 0; i < 5; i++) SetStepState(i, 0);
            SetProgress(0, "Zahajuji instalaci češtiny...");
            AppendLog("=== Zahajuji instalaci češtiny (v" + VersionStr + " by " + AuthorStr + ") ===");

            try
            {
                string compileWarning = await Task.Run(() => RunInstallation(gameDir, installModMenu));

                SetProgress(100, "Instalace úspěšně dokončena!");
                AppendLog("=== HOTOVO! Čeština byla úspěšně nainstalována. ===");
                RefreshStatus();

                if (string.IsNullOrEmpty(compileWarning))
                {
                    MessageBox.Show(
                        "Český překlad pro Higurashi When They Cry Hou – Ch.1 Onikakushi byl úspěšně nainstalován!\n\n" +
                        "Původní soubory byly bezpečně zazálohovány a české skripty byly zkompilovány.\nHru nyní můžeš normálně spustit.",
                        "Instalace dokončena", MessageBoxButton.OK, MessageBoxImage.Information);
                }
                else
                {
                    MessageBox.Show(
                        "Český překlad byl nainstalován, ale předkompilace skriptů neproběhla čistě:\n\n" +
                        compileWarning + "\n\nHru můžeš normálně spustit – skripty se zkompilují automaticky při prvním spuštění.",
                        "Instalace dokončena s upozorněním", MessageBoxButton.OK, MessageBoxImage.Warning);
                }
            }
            catch (Exception ex)
            {
                if (_currentStep >= 0) SetStepState(_currentStep, 3);
                SetRenaExpression(_renaSad);
                AppendLog("[CHYBA] " + ex.Message);
                SetProgress(0, "Instalace selhala.");
                MessageBox.Show("Při instalaci došlo k chybě:\n\n" + ex.Message,
                    "Chyba instalace", MessageBoxButton.OK, MessageBoxImage.Error);
            }
            finally
            {
                SetBusy(false);
                _currentStep = -1;
                SetRenaExpression(_renaNormal);
                RefreshStatus();
            }
        }

        private static string ComputeSha256(string filePath)
        {
            using (var sha = SHA256.Create())
            using (var fs = File.OpenRead(filePath))
            {
                var hash = sha.ComputeHash(fs);
                var sb = new StringBuilder(hash.Length * 2);
                foreach (byte b in hash) sb.Append(b.ToString("X2"));
                return sb.ToString();
            }
        }

        private string RunInstallation(string gameDir, bool installModMenu)
        {
            string exePath = System.IO.Path.Combine(gameDir, "HigurashiEp01.exe");
            string dataDir = System.IO.Path.Combine(gameDir, "HigurashiEp01_Data");
            string saDir = System.IO.Path.Combine(dataDir, "StreamingAssets");
            string updDir = System.IO.Path.Combine(saDir, "Update");
            string compDir = System.IO.Path.Combine(saDir, "CompiledUpdateScripts");
            string dllPath = System.IO.Path.Combine(dataDir, "Managed", "Assembly-CSharp.dll");
            string bakDir = System.IO.Path.Combine(dataDir, BackupFolderName);
            string bakTmpDir = bakDir + "_tmp";

            // STEP 1: Atomic Backup
            Dispatcher.Invoke(() => { SetStepState(0, 1); SetProgress(10, "Vytvářím zálohu původních souborů..."); });
            if (!IsBackupValid(bakDir))
            {
                // Clean up any incomplete backup or leftover temp folder
                if (Directory.Exists(bakDir))
                    Directory.Delete(bakDir, true);
                if (Directory.Exists(bakTmpDir))
                    Directory.Delete(bakTmpDir, true);

                LogAsync("Vytvářím zálohu původních souborů do " + BackupFolderName + "...");
                try
                {
                    Directory.CreateDirectory(bakTmpDir);
                    CopyDirectory(updDir, System.IO.Path.Combine(bakTmpDir, "Update"));
                    CopyIfExists(System.IO.Path.Combine(dataDir, "tips.json"), System.IO.Path.Combine(bakTmpDir, "tips.json"));
                    CopyIfExists(System.IO.Path.Combine(dataDir, "sharedassets0.assets"), System.IO.Path.Combine(bakTmpDir, "sharedassets0.assets"));
                    CopyIfExists(dllPath, System.IO.Path.Combine(bakTmpDir, "Assembly-CSharp.dll"));
                    foreach (var sub in new[] { "text", "scenario", "tips" })
                    {
                        string srcCg = System.IO.Path.Combine(saDir, "CG", sub);
                        if (Directory.Exists(srcCg))
                            CopyDirectory(srcCg, System.IO.Path.Combine(bakTmpDir, "CG_" + sub));
                    }
                    Directory.Move(bakTmpDir, bakDir);
                    LogAsync("Záloha původních souborů dokončena.");
                }
                catch
                {
                    try { if (Directory.Exists(bakTmpDir)) Directory.Delete(bakTmpDir, true); } catch { }
                    throw;
                }
            }
            else
            {
                // Ensure Assembly-CSharp.dll is also backed up if an older backup predates v1.2
                string bakDll = System.IO.Path.Combine(bakDir, "Assembly-CSharp.dll");
                if (!File.Exists(bakDll) && File.Exists(dllPath))
                {
                    CopyIfExists(dllPath, bakDll);
                    LogAsync("Doplněna záloha původního Assembly-CSharp.dll.");
                }
                else
                {
                    LogAsync("Záloha původních souborů již existuje (ponechávám beze změny).");
                }
            }
            Dispatcher.Invoke(() => { SetStepState(0, 2); SetProgress(24, "Instaluji české herní texty..."); SetStepState(1, 1); });

            var asm = Assembly.GetExecutingAssembly();
            bool modMenuInstalled = false;
            using (var resStream = asm.GetManifestResourceStream("payload.zip"))
            {
                if (resStream == null)
                    throw new Exception("Vnitřní balíček payload.zip nebyl v instalátoru nalezen!");

                using (var archive = new ZipArchive(resStream, ZipArchiveMode.Read))
                {
                    // STEP 2: Scripts (Update/*.txt)
                    int txtCount = 0;
                    foreach (var entry in archive.Entries.Where(en => en.FullName.StartsWith("Update/", StringComparison.OrdinalIgnoreCase) && !string.IsNullOrEmpty(en.Name)))
                    {
                        string dest = System.IO.Path.Combine(updDir, entry.Name);
                        entry.ExtractToFile(dest, true);
                        txtCount++;
                    }
                    LogAsync("Nainstalováno " + txtCount + " českých skriptů.");
                    Dispatcher.Invoke(() => { SetStepState(1, 2); SetProgress(48, "Instaluji Tipy a textovou grafiku..."); SetStepState(2, 1); });

                    // STEP 3: tips.json + CG/*
                    var tipsEntry = archive.GetEntry("tips.json");
                    if (tipsEntry != null)
                        tipsEntry.ExtractToFile(System.IO.Path.Combine(dataDir, "tips.json"), true);

                    int cgCount = 0;
                    foreach (var entry in archive.Entries.Where(en => en.FullName.StartsWith("CG/", StringComparison.OrdinalIgnoreCase) && !string.IsNullOrEmpty(en.Name)))
                    {
                        string rel = entry.FullName.Replace('/', System.IO.Path.DirectorySeparatorChar);
                        string dest = System.IO.Path.Combine(saDir, rel);
                        Directory.CreateDirectory(System.IO.Path.GetDirectoryName(dest));
                        entry.ExtractToFile(dest, true);
                        cgCount++;
                    }
                    LogAsync("Nainstalovány české názvy Tipů a " + cgCount + " grafických textů.");
                    Dispatcher.Invoke(() => { SetStepState(2, 2); SetProgress(66, "Instaluji české menu a UI..."); SetStepState(3, 1); });

                    // STEP 4: sharedassets0.assets + optional F10 Mod Menu DLL (with SHA-256 version safety check!)
                    var assetsEntry = archive.GetEntry("sharedassets0.assets");
                    if (assetsEntry != null)
                    {
                        LogAsync("Instaluji české menu a rozhraní (sharedassets0.assets)...");
                        assetsEntry.ExtractToFile(System.IO.Path.Combine(dataDir, "sharedassets0.assets"), true);
                    }

                    if (installModMenu)
                    {
                        var dllEntry = archive.GetEntry("Assembly-CSharp_cz.dll");
                        if (dllEntry != null && File.Exists(dllPath))
                        {
                            string curHash = ComputeSha256(dllPath);
                            if (AllowedDllSha256.Contains(curHash, StringComparer.OrdinalIgnoreCase))
                            {
                                dllEntry.ExtractToFile(dllPath, true);
                                modMenuInstalled = true;
                                LogAsync("Nainstalován český překlad F10 menu 07th-Modu (SHA-256 ověřeno).");
                            }
                            else
                            {
                                LogAsync("[UPOZORNĚNÍ] Zjištěna jiná verze 07th-Modu (odlišný Assembly-CSharp.dll) – překlad F10 menu byl z bezpečnostních důvodů přeskočen. Hlavní čeština byla nainstalována v pořádku.");
                            }
                        }
                    }
                    else if (File.Exists(dllPath))
                    {
                        // If reinstalling without F10 menu translation, restore original DLL from backup if CZ DLL was installed
                        string curHash = ComputeSha256(dllPath);
                        bool isCzDll = AllowedDllSha256.Contains(curHash, StringComparer.OrdinalIgnoreCase)
                                       && !curHash.Equals(OriginalDllSha256, StringComparison.OrdinalIgnoreCase);
                        string bakDll = System.IO.Path.Combine(bakDir, "Assembly-CSharp.dll");
                        if (isCzDll && File.Exists(bakDll))
                        {
                            File.Copy(bakDll, dllPath, true);
                            LogAsync("Obnoven původní Assembly-CSharp.dll ze zálohy (F10 menu bez překladu).");
                        }
                    }
                    Dispatcher.Invoke(() => { SetStepState(3, 2); SetProgress(80, "Kompiluji české skripty..."); SetStepState(4, 1); });
                }
            }

            // STEP 5: Clear .mg cache, compile scripts cleanly, then write marker!
            if (Directory.Exists(compDir))
            {
                foreach (var mg in Directory.GetFiles(compDir, "*.mg"))
                {
                    try { File.Delete(mg); } catch { }
                }
            }

            string compileWarning = null;
            LogAsync("Kompiluji české skripty herním enginem (chvilku strpení)...");
            var psi = new ProcessStartInfo
            {
                FileName = exePath,
                Arguments = "quitaftercompile -nosteam -batchmode -nographics",
                WorkingDirectory = gameDir,
                UseShellExecute = false,
                CreateNoWindow = true
            };
            using (var proc = Process.Start(psi))
            {
                if (proc != null)
                {
                    bool exited = proc.WaitForExit(120000);
                    if (!exited)
                    {
                        try { proc.Kill(); } catch { }
                        compileWarning = "Kompilace skriptů přesáhla časový limit (2 minuty) a byla ukončena.";
                        LogAsync("[UPOZORNĚNÍ] " + compileWarning);
                    }
                    else if (proc.ExitCode != 0)
                    {
                        compileWarning = "Kompilace skriptů skončila s návratovým kódem " + proc.ExitCode + ".";
                        LogAsync("[UPOZORNĚNÍ] " + compileWarning);
                    }
                    else
                    {
                        LogAsync("Kompilace skriptů dokončena (kód: 0).");
                    }
                }
            }

            string markerJson = "{\n  \"version\": \"" + VersionStr + "\",\n  \"author\": \"" + AuthorStr + "\",\n  \"modMenuCz\": " + (modMenuInstalled ? "true" : "false") + ",\n  \"installedAt\": \"" + DateTime.Now.ToString("yyyy-MM-dd HH:mm:ss") + "\"\n}\n";
            File.WriteAllText(System.IO.Path.Combine(dataDir, MarkerFileName), markerJson, Encoding.UTF8);

            Dispatcher.Invoke(() => { SetStepState(4, 2); });
            return compileWarning;
        }

        private async void OnUninstallClick(object sender, RoutedEventArgs e)
        {
            if (_busy) return;
            string gameDir = _txtPath.Text.Trim();
            string dataDir = System.IO.Path.Combine(gameDir, "HigurashiEp01_Data");
            string bakDir = System.IO.Path.Combine(dataDir, BackupFolderName);

            if (!IsBackupValid(bakDir))
            {
                MessageBox.Show("Ve složce hry nebyla nalezena platná záloha původních souborů (" + BackupFolderName + ").",
                    "Záloha nenalezena", MessageBoxButton.OK, MessageBoxImage.Warning);
                return;
            }

            if (!EnsureCanModifyGame(dataDir))
                return;

            SetRenaExpression(_renaSad);
            var ans = MessageBox.Show(
                "Opravdu chceš odinstalovat češtinu a obnovit původní soubory 07th-Modu ze zálohy?",
                "Odinstalovat češtinu", MessageBoxButton.YesNo, MessageBoxImage.Question);
            if (ans != MessageBoxResult.Yes)
            {
                SetRenaExpression(_renaNormal);
                return;
            }

            SetBusy(true);
            for (int i = 0; i < 5; i++) SetStepState(i, 0);
            SetProgress(15, "Obnovuji původní soubory ze zálohy...");
            AppendLog("=== Zahajuji odinstalaci češtiny ===");

            try
            {
                await Task.Run(() =>
                {
                    string saDir = System.IO.Path.Combine(dataDir, "StreamingAssets");
                    string updDir = System.IO.Path.Combine(saDir, "Update");
                    string compDir = System.IO.Path.Combine(saDir, "CompiledUpdateScripts");

                    string bakUpd = System.IO.Path.Combine(bakDir, "Update");
                    if (Directory.Exists(bakUpd)) CopyDirectory(bakUpd, updDir);
                    CopyIfExists(System.IO.Path.Combine(bakDir, "tips.json"), System.IO.Path.Combine(dataDir, "tips.json"));
                    CopyIfExists(System.IO.Path.Combine(bakDir, "sharedassets0.assets"), System.IO.Path.Combine(dataDir, "sharedassets0.assets"));
                    CopyIfExists(System.IO.Path.Combine(bakDir, "Assembly-CSharp.dll"), System.IO.Path.Combine(dataDir, "Managed", "Assembly-CSharp.dll"));
                    foreach (var sub in new[] { "text", "scenario", "tips" })
                    {
                        string bCg = System.IO.Path.Combine(bakDir, "CG_" + sub);
                        if (Directory.Exists(bCg))
                            CopyDirectory(bCg, System.IO.Path.Combine(saDir, "CG", sub));
                    }
                    if (Directory.Exists(compDir))
                    {
                        foreach (var mg in Directory.GetFiles(compDir, "*.mg"))
                        {
                            try { File.Delete(mg); } catch { }
                        }
                    }
                    string marker = System.IO.Path.Combine(dataDir, MarkerFileName);
                    if (File.Exists(marker)) File.Delete(marker);

                    // Remove backup folder after clean restore so future 07th-Mod updates get a fresh backup
                    try { Directory.Delete(bakDir, true); } catch { }
                });

                SetProgress(100, "Původní soubory byly obnoveny.");
                AppendLog("Čeština byla odinstalována a původní soubory 07th-Modu obnoveny.");
                RefreshStatus();
                MessageBox.Show("Čeština byla úspěšně odinstalována a původní soubory byly obnoveny.",
                    "Odinstalace dokončena", MessageBoxButton.OK, MessageBoxImage.Information);
            }
            catch (Exception ex)
            {
                AppendLog("[CHYBA] " + ex.Message);
                MessageBox.Show("Chyba při obnově ze zálohy:\n\n" + ex.Message,
                    "Chyba", MessageBoxButton.OK, MessageBoxImage.Error);
            }
            finally
            {
                SetBusy(false);
                SetRenaExpression(_renaNormal);
                RefreshStatus();
            }
        }

        private Hyperlink MakeClickableLink(string url, string label = null)
        {
            var hl = new Hyperlink(new Run(label ?? url))
            {
                NavigateUri = new Uri(url),
                Foreground = B("#FF6B78"),
                FontWeight = FontWeights.SemiBold
            };
            hl.RequestNavigate += (s, ev) =>
            {
                try
                {
                    Process.Start(new ProcessStartInfo(ev.Uri.AbsoluteUri) { UseShellExecute = true });
                }
                catch { }
                ev.Handled = true;
            };
            return hl;
        }

        private void ShowHelpDialog(string capturePath = null)
        {
            var dlg = new Window
            {
                Owner = this,
                Title = "Nápověda – Instalátor češtiny",
                Width = 500,
                SizeToContent = SizeToContent.Height,
                ResizeMode = ResizeMode.NoResize,
                WindowStartupLocation = WindowStartupLocation.CenterOwner,
                Background = B("#18131E"),
                FontFamily = new FontFamily("Segoe UI")
            };

            var stack = new StackPanel { Margin = new Thickness(22, 18, 22, 18) };

            stack.Children.Add(new TextBlock
            {
                Text = "Higurashi When They Cry Hou – Ch.1 Onikakushi",
                Foreground = Brushes.White,
                FontWeight = FontWeights.Bold,
                FontSize = 15
            });
            stack.Children.Add(new TextBlock
            {
                Text = "Čeština v" + VersionStr + "  •  Autor: " + AuthorStr,
                Foreground = B("#E88590"),
                FontSize = 12,
                Margin = new Thickness(0, 2, 0, 14)
            });

            stack.Children.Add(new TextBlock
            {
                Text = "POŽADAVKY",
                Foreground = B("#F08A3C"),
                FontWeight = FontWeights.Bold,
                FontSize = 11.5,
                Margin = new Thickness(0, 0, 0, 4)
            });
            stack.Children.Add(new TextBlock
            {
                Text = "• Nainstalovaná hra Higurashi When They Cry Hou – Ch.1 Onikakushi",
                Foreground = B("#E5D8DE"),
                FontSize = 12.5,
                TextWrapping = TextWrapping.Wrap
            });

            // Clickable hyperlink to https://07th-mod.com !
            var modLine = new TextBlock
            {
                Foreground = B("#E5D8DE"),
                FontSize = 12.5,
                TextWrapping = TextWrapping.Wrap,
                Margin = new Thickness(0, 3, 0, 12)
            };
            modLine.Inlines.Add(new Run("• Správně nainstalovaný 07th-Mod (ke stažení zde: "));
            modLine.Inlines.Add(MakeClickableLink(ModUrl, "https://07th-mod.com"));
            modLine.Inlines.Add(new Run(")"));
            stack.Children.Add(modLine);

            stack.Children.Add(new TextBlock
            {
                Text = "SVĚTÝLKA STAVU",
                Foreground = B("#F08A3C"),
                FontWeight = FontWeights.Bold,
                FontSize = 11.5,
                Margin = new Thickness(0, 0, 0, 4)
            });
            stack.Children.Add(new TextBlock
            {
                Text = "• Zelená = vše v pořádku / aktuální verze nainstalována\n• Oranžová = neúplný 07th-Mod nebo starší verze češtiny (dostupná aktualizace)\n• Červená = chybí hra nebo 07th-Mod (instalace bude zrušena)",
                Foreground = B("#D8C7D0"),
                FontSize = 12.5,
                TextWrapping = TextWrapping.Wrap,
                LineHeight = 20,
                Margin = new Thickness(0, 0, 0, 12)
            });

            stack.Children.Add(new TextBlock
            {
                Text = "TIP PRO STEAM",
                Foreground = B("#F08A3C"),
                FontWeight = FontWeights.Bold,
                FontSize = 11.5,
                Margin = new Thickness(0, 0, 0, 4)
            });
            stack.Children.Add(new TextBlock
            {
                Text = "V knihovně Steam klikni pravým tlačítkem na hru -> Spravovat -> Procházet místní soubory a tuto složku vyber v instalátoru.",
                Foreground = B("#D8C7D0"),
                FontSize = 12.5,
                TextWrapping = TextWrapping.Wrap,
                Margin = new Thickness(0, 0, 0, 16)
            });

            var btnOk = MakeGradientButton("Zavřít", "#DF293B", "#A61B2B", "#FF5C6C", 13, 120, 34);
            btnOk.HorizontalAlignment = HorizontalAlignment.Right;
            btnOk.Click += (s, e) => dlg.Close();
            stack.Children.Add(btnOk);

            dlg.Content = stack;

            if (!string.IsNullOrEmpty(capturePath))
            {
                dlg.ContentRendered += (s, e) =>
                {
                    try { SaveWindowScreenshot(dlg, capturePath); } catch { }
                    dlg.Close();
                };
            }
            dlg.ShowDialog();
        }

        private void ShowMissingModDialog(string reason)
        {
            var dlg = new Window
            {
                Owner = this,
                Title = "Chybí 07th-Mod – instalace zrušena",
                Width = 490,
                SizeToContent = SizeToContent.Height,
                ResizeMode = ResizeMode.NoResize,
                WindowStartupLocation = WindowStartupLocation.CenterOwner,
                Background = B("#1A1219"),
                FontFamily = new FontFamily("Segoe UI")
            };

            var stack = new StackPanel { Margin = new Thickness(22, 18, 22, 18) };
            stack.Children.Add(new TextBlock
            {
                Text = "Instalace byla zrušena!",
                Foreground = B("#FF5A68"),
                FontWeight = FontWeights.Bold,
                FontSize = 16,
                Margin = new Thickness(0, 0, 0, 8)
            });
            stack.Children.Add(new TextBlock
            {
                Text = reason,
                Foreground = Brushes.White,
                FontWeight = FontWeights.SemiBold,
                FontSize = 12.5,
                TextWrapping = TextWrapping.Wrap,
                Margin = new Thickness(0, 0, 0, 10)
            });

            var info = new TextBlock
            {
                Foreground = B("#D8C7D0"),
                FontSize = 12.5,
                TextWrapping = TextWrapping.Wrap,
                LineHeight = 20,
                Margin = new Thickness(0, 0, 0, 16)
            };
            info.Inlines.Add(new Run("Tento český překlad vyžaduje správně nainstalovaný 07th-Mod (japonský dabing, necenzurované skripty a UI).\n\nNainstaluj prosím nejprve 07th-Mod ze stránky "));
            info.Inlines.Add(MakeClickableLink(ModUrl, "https://07th-mod.com"));
            info.Inlines.Add(new Run(" a poté spusť instalátor znovu."));
            stack.Children.Add(info);

            var btnOk = MakeGradientButton("Rozumím", "#DF293B", "#A61B2B", "#FF5C6C", 13, 120, 34);
            btnOk.HorizontalAlignment = HorizontalAlignment.Right;
            btnOk.Click += (s, e) => dlg.Close();
            stack.Children.Add(btnOk);

            dlg.Content = stack;
            dlg.ShowDialog();
        }

        private void SetBusy(bool busy)
        {
            _busy = busy;
            _btnInstall.IsEnabled = !busy;
            _btnBrowse.IsEnabled = !busy;
            _txtPath.IsEnabled = !busy;
            _chkModMenu.IsEnabled = !busy;
            _btnUninstall.IsEnabled = !busy && _lastCheck.GameFound && _lastCheck.BackupExists;
        }

        private void SetProgress(double pct, string status)
        {
            _progressBar.Value = pct;
            _lblPct.Text = ((int)pct) + " %";
            _lblStatusText.Text = status;
        }

        private void AppendLog(string msg)
        {
            if (_txtLog.Text.Length > 0) _txtLog.AppendText(Environment.NewLine);
            _txtLog.AppendText(msg);
            _txtLog.ScrollToEnd();
        }

        private void LogAsync(string msg)
        {
            Dispatcher.Invoke(() => AppendLog(msg));
        }

        private static void CopyIfExists(string src, string dst)
        {
            if (File.Exists(src)) File.Copy(src, dst, true);
        }

        private static void CopyDirectory(string srcDir, string dstDir)
        {
            Directory.CreateDirectory(dstDir);
            foreach (var file in Directory.GetFiles(srcDir))
                File.Copy(file, System.IO.Path.Combine(dstDir, System.IO.Path.GetFileName(file)), true);
            foreach (var sub in Directory.GetDirectories(srcDir))
                CopyDirectory(sub, System.IO.Path.Combine(dstDir, System.IO.Path.GetFileName(sub)));
        }
    }
}
