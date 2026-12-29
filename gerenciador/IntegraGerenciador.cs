using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.IO.Compression;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Text;
using System.Windows.Forms;
using Microsoft.Win32;

[assembly: AssemblyTitle("Gerenciador Integra")]
[assembly: AssemblyDescription("Mostra o passo a passo manual para instalar a extensão Integra nos navegadores do Windows")]
[assembly: AssemblyCompany("Integra")]
[assembly: AssemblyProduct("Integra — Tecnologia que inclui.")]
[assembly: AssemblyVersion("1.2.0.0")]
[assembly: AssemblyFileVersion("1.2.0.0")]

namespace IntegraGerenciador
{
    internal static class Cores
    {
        public static readonly Color Fundo = Color.FromArgb(251, 247, 238);
        public static readonly Color Navy = Color.FromArgb(27, 42, 74);
        public static readonly Color NavyEscuro = Color.FromArgb(18, 32, 59);
        public static readonly Color Verde = Color.FromArgb(46, 125, 107);
        public static readonly Color CremeClaro = Color.FromArgb(241, 234, 216);
        public static readonly Color Suave = Color.FromArgb(61, 78, 110);
        public static readonly Color Vermelho = Color.FromArgb(164, 38, 44);
    }

    internal sealed class ErroAmigavel : Exception
    {
        public ErroAmigavel(string mensagem) : base(mensagem) { }
    }

    internal static class Mensagens
    {
        public static string Explicar(Exception ex)
        {
            ErroAmigavel amigavel = ex as ErroAmigavel;
            if (amigavel != null) return amigavel.Message;
            return "Algo deu errado ao preparar a Integra. Feche outras janelas do gerenciador e tente de novo. Detalhe: " + ex.Message;
        }
    }

    internal static class Config
    {
        public const string VersaoGerenciador = "1.2.0";
        public const string VersaoExtensao = "2.1.0";

        private static string PastaTeste
        {
            get
            {
                string valor = Environment.GetEnvironmentVariable("INTEGRA_GERENCIADOR_BASE");
                if (string.IsNullOrEmpty(valor)) return "";
                return Path.GetFullPath(valor);
            }
        }

        public static bool ModoTeste { get { return PastaTeste.Length > 0; } }

        public static string PastaLocal
        {
            get
            {
                string teste = PastaTeste;
                if (teste.Length > 0) return teste;
                return Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "Integra");
            }
        }

        public static string PastaExtensao { get { return Path.Combine(PastaLocal, "Extensao"); } }
        public static string CaminhoExeInstalado { get { return Path.Combine(PastaLocal, "IntegraGerenciador.exe"); } }
        public static string CaminhoIcone { get { return Path.Combine(PastaLocal, "Integra.ico"); } }
        public static string CaminhoIconePng { get { return Path.Combine(PastaLocal, "icone.png"); } }
        public static string CaminhoBoasVindasLocal { get { return Path.Combine(PastaLocal, "boas-vindas.html"); } }
        public static string CaminhoSelo { get { return Path.Combine(PastaLocal, "versao.txt"); } }
        public static string CaminhoSelecao { get { return Path.Combine(PastaLocal, "selecao.txt"); } }

        public static string CaminhoAtalhoDesktop
        {
            get
            {
                string teste = PastaTeste;
                if (teste.Length > 0)
                {
                    return Path.Combine(Path.Combine(teste, "Atalhos"), "Integra.lnk");
                }
                return Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory), "Integra.lnk");
            }
        }

        public static string CaminhoAtalhoMenuIniciar
        {
            get
            {
                string teste = PastaTeste;
                if (teste.Length > 0)
                {
                    return Path.Combine(Path.Combine(Path.Combine(teste, "Atalhos"), "MenuIniciar"), "Integra.lnk");
                }
                return Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Programs), "Integra.lnk");
            }
        }

        /// <summary>Atalho criado pela versão 1.1.1; é apagado para não deixar atalho duplicado.</summary>
        public static string CaminhoAtalhoLegadoOutroNavegador
        {
            get
            {
                string teste = PastaTeste;
                if (teste.Length > 0)
                {
                    return Path.Combine(Path.Combine(teste, "Atalhos"), "Integra - instalar em outro navegador.lnk");
                }
                return Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Programs), "Integra - instalar em outro navegador.lnk");
            }
        }
    }

    internal static class Recursos
    {
        public static byte[] LerRecurso(string nome)
        {
            using (Stream s = Assembly.GetExecutingAssembly().GetManifestResourceStream(nome))
            {
                if (s == null) throw new InvalidOperationException("Recurso interno ausente: " + nome);
                using (MemoryStream ms = new MemoryStream())
                {
                    s.CopyTo(ms);
                    return ms.ToArray();
                }
            }
        }

        public static void ExtrairRecurso(string nome, string destino)
        {
            string pasta = Path.GetDirectoryName(destino);
            if (!string.IsNullOrEmpty(pasta)) Directory.CreateDirectory(pasta);
            File.WriteAllBytes(destino, LerRecurso(nome));
        }

        public static Icon CriarIcone()
        {
            byte[] dados = LerRecurso("Integra.icone.ico");
            using (MemoryStream ms = new MemoryStream(dados))
            {
                return new Icon(ms);
            }
        }

        public static Image CriarImagemIcone()
        {
            byte[] dados = LerRecurso("Integra.icone.png");
            using (MemoryStream ms = new MemoryStream(dados))
            using (Image temporaria = Image.FromStream(ms))
            {
                return new Bitmap(temporaria);
            }
        }

        public static string LerRegistro(string chave)
        {
            try
            {
                using (RegistryKey k = Registry.CurrentUser.OpenSubKey(chave))
                {
                    if (k != null)
                    {
                        object v = k.GetValue("");
                        if (v != null) return v.ToString();
                    }
                }
            }
            catch { }
            try
            {
                using (RegistryKey k = Registry.LocalMachine.OpenSubKey(chave))
                {
                    if (k != null)
                    {
                        object v = k.GetValue("");
                        if (v != null) return v.ToString();
                    }
                }
            }
            catch { }
            return null;
        }

        public static string Aspas(string valor)
        {
            return "\"" + valor + "\"";
        }
    }

    /// <summary>Navegador encontrado no computador. Todos usam o passo a passo manual.</summary>
    internal sealed class NavegadorInfo
    {
        public string Id;
        public string Nome;
        public string CaminhoExe;
        public string UrlExtensoes;
        public string UrlDownload;

        public override string ToString()
        {
            return Nome;
        }
    }

    internal static class Navegadores
    {
        private static readonly string[] Ids = new string[] { "edge", "chrome", "brave", "opera", "firefox" };

        public static bool IdConhecido(string id)
        {
            for (int i = 0; i < Ids.Length; i++)
            {
                if (string.Equals(Ids[i], id, StringComparison.OrdinalIgnoreCase)) return true;
            }
            return false;
        }

        private static NavegadorInfo Modelo(string id)
        {
            NavegadorInfo n = new NavegadorInfo();
            n.Id = id.ToLowerInvariant();
            if (n.Id == "edge")
            {
                n.Nome = "Microsoft Edge";
                n.UrlExtensoes = "edge://extensions/";
                n.UrlDownload = "https://www.microsoft.com/edge";
            }
            else if (n.Id == "chrome")
            {
                n.Nome = "Google Chrome";
                n.UrlExtensoes = "chrome://extensions/";
                n.UrlDownload = "https://www.google.com/chrome/";
            }
            else if (n.Id == "brave")
            {
                n.Nome = "Brave";
                n.UrlExtensoes = "brave://extensions/";
                n.UrlDownload = "https://brave.com/download/";
            }
            else if (n.Id == "opera")
            {
                n.Nome = "Opera";
                n.UrlExtensoes = "opera://extensions/";
                n.UrlDownload = "https://www.opera.com/download";
            }
            else
            {
                n.Nome = "Mozilla Firefox";
                n.UrlExtensoes = "about:debugging#/runtime/this-firefox";
                n.UrlDownload = "https://www.mozilla.org/firefox/new/";
            }
            return n;
        }

        private static string EncontrarExe(string id)
        {
            string pf = Environment.GetFolderPath(Environment.SpecialFolder.ProgramFiles);
            string pf86 = Environment.GetFolderPath(Environment.SpecialFolder.ProgramFilesX86);
            string local = Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);
            List<string> candidatos = new List<string>();
            string registro = null;

            if (id == "edge")
            {
                candidatos.Add(Combinar(pf86, @"Microsoft\Edge\Application\msedge.exe"));
                candidatos.Add(Combinar(pf, @"Microsoft\Edge\Application\msedge.exe"));
                candidatos.Add(Combinar(local, @"Microsoft\Edge\Application\msedge.exe"));
                registro = "msedge.exe";
            }
            else if (id == "chrome")
            {
                candidatos.Add(Combinar(pf86, @"Google\Chrome\Application\chrome.exe"));
                candidatos.Add(Combinar(pf, @"Google\Chrome\Application\chrome.exe"));
                candidatos.Add(Combinar(local, @"Google\Chrome\Application\chrome.exe"));
                registro = "chrome.exe";
            }
            else if (id == "brave")
            {
                candidatos.Add(Combinar(pf86, @"BraveSoftware\Brave-Browser\Application\brave.exe"));
                candidatos.Add(Combinar(pf, @"BraveSoftware\Brave-Browser\Application\brave.exe"));
                candidatos.Add(Combinar(local, @"BraveSoftware\Brave-Browser\Application\brave.exe"));
                registro = "brave.exe";
            }
            else if (id == "opera")
            {
                candidatos.Add(Combinar(local, @"Programs\Opera\opera.exe"));
                candidatos.Add(Combinar(local, @"Programs\Opera\launcher.exe"));
                candidatos.Add(Combinar(pf86, @"Opera\opera.exe"));
                candidatos.Add(Combinar(pf, @"Opera\opera.exe"));
                candidatos.Add(Combinar(pf86, @"Opera\launcher.exe"));
                candidatos.Add(Combinar(pf, @"Opera\launcher.exe"));
                registro = "opera.exe";
            }
            else
            {
                candidatos.Add(Combinar(pf, @"Mozilla Firefox\firefox.exe"));
                candidatos.Add(Combinar(pf86, @"Mozilla Firefox\firefox.exe"));
                candidatos.Add(Combinar(local, @"Mozilla Firefox\firefox.exe"));
                registro = "firefox.exe";
            }

            for (int i = 0; i < candidatos.Count; i++)
            {
                if (!string.IsNullOrEmpty(candidatos[i]) && File.Exists(candidatos[i])) return candidatos[i];
            }
            if (!string.IsNullOrEmpty(registro))
            {
                string caminho = Recursos.LerRegistro(@"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\" + registro);
                if (!string.IsNullOrEmpty(caminho))
                {
                    caminho = caminho.Trim().Trim('"');
                    if (File.Exists(caminho)) return caminho;
                }
            }
            return null;
        }

        private static string Combinar(string basePasta, string relativo)
        {
            if (string.IsNullOrEmpty(basePasta)) return null;
            return Path.Combine(basePasta, relativo);
        }

        /// <summary>
        /// Lista os navegadores instalados. Para testes de desenvolvimento, a variável
        /// INTEGRA_GERENCIADOR_NAVEGADORES substitui a detecção real:
        /// "nenhum" ou itens "id=caminho" separados por ponto e vírgula.
        /// </summary>
        public static List<NavegadorInfo> Detectar()
        {
            string simulado = Environment.GetEnvironmentVariable("INTEGRA_GERENCIADOR_NAVEGADORES");
            if (simulado != null)
            {
                Dictionary<string, string> caminhos = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase);
                string texto = simulado.Trim();
                if (texto.Length > 0 && !string.Equals(texto, "nenhum", StringComparison.OrdinalIgnoreCase))
                {
                    string[] partes = texto.Split(new char[] { ';' }, StringSplitOptions.RemoveEmptyEntries);
                    for (int i = 0; i < partes.Length; i++)
                    {
                        string parte = partes[i].Trim();
                        if (parte.Length == 0) continue;
                        int igual = parte.IndexOf('=');
                        string id = igual >= 0 ? parte.Substring(0, igual).Trim() : parte;
                        string caminho = igual >= 0 ? parte.Substring(igual + 1).Trim() : "";
                        if (!IdConhecido(id)) continue;
                        if (caminho.Length == 0) caminho = EncontrarExe(id.ToLowerInvariant());
                        if (!string.IsNullOrEmpty(caminho)) caminhos[id.ToLowerInvariant()] = caminho;
                    }
                }

                List<NavegadorInfo> listaSimulada = new List<NavegadorInfo>();
                for (int i = 0; i < Ids.Length; i++)
                {
                    string caminho;
                    if (caminhos.TryGetValue(Ids[i], out caminho))
                    {
                        NavegadorInfo n = Modelo(Ids[i]);
                        n.CaminhoExe = caminho;
                        listaSimulada.Add(n);
                    }
                }
                return listaSimulada;
            }

            List<NavegadorInfo> lista = new List<NavegadorInfo>();
            for (int i = 0; i < Ids.Length; i++)
            {
                string caminho = EncontrarExe(Ids[i]);
                if (string.IsNullOrEmpty(caminho)) continue;
                NavegadorInfo n = Modelo(Ids[i]);
                n.CaminhoExe = caminho;
                lista.Add(n);
            }
            return lista;
        }
    }

    /// <summary>
    /// Arquivos locais, atalhos e aberturas manuais. O gerenciador não instala
    /// nada sozinho no navegador e não cria perfis separados.
    /// </summary>
    internal static class Fluxo
    {
        public static bool NaoAbrirExterno()
        {
            string valor = Environment.GetEnvironmentVariable("INTEGRA_GERENCIADOR_NAO_ABRIR");
            return valor == "1" || string.Equals(valor, "true", StringComparison.OrdinalIgnoreCase);
        }

        public static bool EstaInstalado()
        {
            return File.Exists(Config.CaminhoExeInstalado)
                && File.Exists(Path.Combine(Config.PastaExtensao, "manifest.json"))
                && File.Exists(Config.CaminhoAtalhoDesktop);
        }

        public static void GarantirArquivos()
        {
            PrepararArquivos();
            CriarAtalhos();
        }

        private static void PrepararArquivos()
        {
            string selo = Config.VersaoGerenciador + "|" + Config.VersaoExtensao + "|" + Recursos.LerRecurso("Integra.extensao.zip").Length.ToString();
            bool seloOk = false;
            bool arquivosOk = File.Exists(Config.CaminhoSelo)
                && File.Exists(Path.Combine(Config.PastaExtensao, "manifest.json"))
                && File.Exists(Config.CaminhoIcone)
                && File.Exists(Config.CaminhoIconePng)
                && File.Exists(Config.CaminhoBoasVindasLocal)
                && File.Exists(Config.CaminhoExeInstalado);
            if (arquivosOk)
            {
                try
                {
                    seloOk = File.ReadAllText(Config.CaminhoSelo, Encoding.UTF8).Trim() == selo;
                }
                catch
                {
                    seloOk = false;
                }
            }

            if (!seloOk)
            {
                try
                {
                    if (Directory.Exists(Config.PastaExtensao)) Directory.Delete(Config.PastaExtensao, true);
                    Directory.CreateDirectory(Config.PastaExtensao);

                    using (Stream s = Assembly.GetExecutingAssembly().GetManifestResourceStream("Integra.extensao.zip"))
                    {
                        if (s == null) throw new InvalidOperationException("Recurso interno ausente: Integra.extensao.zip");
                        using (ZipArchive zip = new ZipArchive(s, ZipArchiveMode.Read))
                        {
                            foreach (ZipArchiveEntry entrada in zip.Entries)
                            {
                                string nome = entrada.FullName.Replace('/', Path.DirectorySeparatorChar);
                                if (nome.EndsWith(Path.DirectorySeparatorChar.ToString()))
                                {
                                    Directory.CreateDirectory(Path.Combine(Config.PastaExtensao, nome));
                                    continue;
                                }
                                string destino = Path.Combine(Config.PastaExtensao, nome);
                                string pasta = Path.GetDirectoryName(destino);
                                if (!string.IsNullOrEmpty(pasta)) Directory.CreateDirectory(pasta);
                                entrada.ExtractToFile(destino, true);
                            }
                        }
                    }

                    Recursos.ExtrairRecurso("Integra.boas-vindas.html", Config.CaminhoBoasVindasLocal);
                    Recursos.ExtrairRecurso("Integra.icone.png", Config.CaminhoIconePng);
                    Recursos.ExtrairRecurso("Integra.icone.ico", Config.CaminhoIcone);
                    File.WriteAllText(Config.CaminhoSelo, selo, new UTF8Encoding(false));
                }
                catch (IOException ex)
                {
                    throw new ErroAmigavel("Não consegui copiar os arquivos da Integra. Feche o gerenciador aberto em outra janela e tente de novo. (" + ex.Message + ")");
                }
                catch (UnauthorizedAccessException ex)
                {
                    throw new ErroAmigavel("Não consegui copiar os arquivos da Integra. Feche o gerenciador aberto em outra janela e tente de novo. (" + ex.Message + ")");
                }
            }

            AtualizarExecutavelInstalado();
        }

        private static void AtualizarExecutavelInstalado()
        {
            string origem = Assembly.GetExecutingAssembly().Location;
            string destino = Config.CaminhoExeInstalado;
            if (string.Equals(Path.GetFullPath(origem), Path.GetFullPath(destino), StringComparison.OrdinalIgnoreCase)) return;
            try
            {
                byte[] dadosOrigem = File.ReadAllBytes(origem);
                bool igual = false;
                if (File.Exists(destino))
                {
                    byte[] dadosDestino = File.ReadAllBytes(destino);
                    if (dadosOrigem.Length == dadosDestino.Length)
                    {
                        igual = true;
                        for (int i = 0; i < dadosOrigem.Length; i++)
                        {
                            if (dadosOrigem[i] != dadosDestino[i])
                            {
                                igual = false;
                                break;
                            }
                        }
                    }
                }
                if (!igual) File.WriteAllBytes(destino, dadosOrigem);
            }
            catch (Exception ex)
            {
                throw new ErroAmigavel("Não consegui guardar o gerenciador na pasta da Integra. Feche as janelas abertas da Integra e tente de novo. (" + ex.Message + ")");
            }
        }

        private static void CriarAtalhos()
        {
            string exe = Config.CaminhoExeInstalado;
            if (!File.Exists(exe)) throw new ErroAmigavel("O gerenciador não foi copiado para a pasta da Integra. Abra o arquivo IntegraGerenciador.exe de novo.");
            try
            {
                CriarAtalho(Config.CaminhoAtalhoDesktop, exe, "", Config.PastaLocal, Config.CaminhoIcone, "Abrir a Integra");
            }
            catch (Exception ex)
            {
                throw new ErroAmigavel("Não consegui criar o atalho Integra na área de trabalho. (" + ex.Message + ")");
            }
            try
            {
                CriarAtalho(Config.CaminhoAtalhoMenuIniciar, exe, "", Config.PastaLocal, Config.CaminhoIcone, "Abrir a Integra");
            }
            catch
            {
                // O atalho do menu Iniciar é opcional.
            }
            ApagarArquivo(Config.CaminhoAtalhoLegadoOutroNavegador);
        }

        private static void CriarAtalho(string caminho, string destino, string argumentos, string pastaTrabalho, string icone, string descricao)
        {
            string pasta = Path.GetDirectoryName(caminho);
            if (!string.IsNullOrEmpty(pasta)) Directory.CreateDirectory(pasta);
            Type tipo = Type.GetTypeFromProgID("WScript.Shell");
            if (tipo == null) throw new InvalidOperationException("WScript.Shell não está disponível.");
            object shell = Activator.CreateInstance(tipo);
            try
            {
                object atalho = tipo.InvokeMember("CreateShortcut", BindingFlags.InvokeMethod, null, shell, new object[] { caminho });
                Type tipoAtalho = atalho.GetType();
                tipoAtalho.InvokeMember("TargetPath", BindingFlags.SetProperty, null, atalho, new object[] { destino });
                tipoAtalho.InvokeMember("Arguments", BindingFlags.SetProperty, null, atalho, new object[] { argumentos });
                tipoAtalho.InvokeMember("WorkingDirectory", BindingFlags.SetProperty, null, atalho, new object[] { pastaTrabalho });
                tipoAtalho.InvokeMember("IconLocation", BindingFlags.SetProperty, null, atalho, new object[] { icone + ",0" });
                tipoAtalho.InvokeMember("Description", BindingFlags.SetProperty, null, atalho, new object[] { descricao });
                tipoAtalho.InvokeMember("WindowStyle", BindingFlags.SetProperty, null, atalho, new object[] { 1 });
                tipoAtalho.InvokeMember("Save", BindingFlags.InvokeMethod, null, atalho, null);
                Marshal.FinalReleaseComObject(atalho);
            }
            finally
            {
                Marshal.FinalReleaseComObject(shell);
            }
        }

        public static void AbrirPastaExtensao()
        {
            if (NaoAbrirExterno()) return;
            try
            {
                Directory.CreateDirectory(Config.PastaExtensao);
                ProcessStartInfo psi = new ProcessStartInfo("explorer.exe", Recursos.Aspas(Config.PastaExtensao));
                psi.UseShellExecute = true;
                Process.Start(psi);
            }
            catch
            {
                // Se o Explorer não abrir, o caminho continua escrito no passo a passo.
            }
        }

        public static void ApagarArquivo(string caminho)
        {
            if (!File.Exists(caminho)) return;
            try { File.SetAttributes(caminho, FileAttributes.Normal); } catch { }
            File.Delete(caminho);
        }
    }

    internal static class Remocao
    {
        public static void Remover()
        {
            try
            {
                if (Directory.Exists(Config.PastaExtensao)) Directory.Delete(Config.PastaExtensao, true);
                // Versões antigas criavam perfis separados (Navegador, Navegador-brave...). Limpa todos.
                if (Directory.Exists(Config.PastaLocal))
                {
                    string[] pastas = Directory.GetDirectories(Config.PastaLocal, "Navegador*");
                    for (int i = 0; i < pastas.Length; i++)
                    {
                        string nome = Path.GetFileName(pastas[i]);
                        if (string.Equals(nome, "Navegador", StringComparison.OrdinalIgnoreCase)
                            || nome.StartsWith("Navegador-", StringComparison.OrdinalIgnoreCase))
                        {
                            Directory.Delete(pastas[i], true);
                        }
                    }
                }

                Fluxo.ApagarArquivo(Config.CaminhoAtalhoDesktop);
                Fluxo.ApagarArquivo(Config.CaminhoAtalhoMenuIniciar);
                Fluxo.ApagarArquivo(Config.CaminhoAtalhoLegadoOutroNavegador);
                Fluxo.ApagarArquivo(Config.CaminhoIcone);
                Fluxo.ApagarArquivo(Config.CaminhoIconePng);
                Fluxo.ApagarArquivo(Config.CaminhoBoasVindasLocal);
                Fluxo.ApagarArquivo(Config.CaminhoSelo);
                Fluxo.ApagarArquivo(Config.CaminhoSelecao);

                bool rodandoInstalado = MesmoCaminho(Assembly.GetExecutingAssembly().Location, Config.CaminhoExeInstalado);
                if (rodandoInstalado)
                {
                    AgendarLimpezaPasta();
                }
                else
                {
                    Fluxo.ApagarArquivo(Config.CaminhoExeInstalado);
                    if (Directory.Exists(Config.PastaLocal))
                    {
                        if (Directory.GetFileSystemEntries(Config.PastaLocal).Length == 0) Directory.Delete(Config.PastaLocal);
                        else AgendarLimpezaPasta();
                    }
                }
            }
            catch (IOException ex)
            {
                throw new ErroAmigavel("Não consegui remover tudo. Feche as janelas abertas da Integra e tente de novo. (" + ex.Message + ")");
            }
            catch (UnauthorizedAccessException ex)
            {
                throw new ErroAmigavel("Não consegui remover tudo. Feche as janelas abertas da Integra e tente de novo. (" + ex.Message + ")");
            }
        }

        private static bool MesmoCaminho(string a, string b)
        {
            return string.Equals(Path.GetFullPath(a), Path.GetFullPath(b), StringComparison.OrdinalIgnoreCase);
        }

        private static void AgendarLimpezaPasta()
        {
            try
            {
                ProcessStartInfo psi = new ProcessStartInfo("cmd.exe", "/c timeout /t 2 /nobreak >nul & rmdir /s /q " + Recursos.Aspas(Config.PastaLocal));
                psi.UseShellExecute = false;
                psi.CreateNoWindow = true;
                psi.WindowStyle = ProcessWindowStyle.Hidden;
                Process.Start(psi);
            }
            catch
            {
                // Se não der para agendar, os arquivos restantes podem ser apagados à mão depois.
            }
        }
    }

    internal sealed class FormInstrucoes : Form
    {
        public FormInstrucoes()
        {
            Text = "Como usar a Integra";
            StartPosition = FormStartPosition.CenterParent;
            ClientSize = new Size(900, 680);
            MinimumSize = new Size(760, 600);
            BackColor = Cores.Fundo;
            ForeColor = Cores.Navy;
            Font = new Font("Segoe UI", 14F, FontStyle.Regular, GraphicsUnit.Point);
            Icon = Recursos.CriarIcone();
            AutoScaleMode = AutoScaleMode.Dpi;
            AutoScaleDimensions = new SizeF(96F, 96F);

            TableLayoutPanel raiz = new TableLayoutPanel();
            raiz.Dock = DockStyle.Fill;
            raiz.ColumnCount = 1;
            raiz.RowCount = 3;
            raiz.ColumnStyles.Add(new ColumnStyle(SizeType.Percent, 100F));
            raiz.RowStyles.Add(new RowStyle(SizeType.Absolute, 76F));
            raiz.RowStyles.Add(new RowStyle(SizeType.Percent, 100F));
            raiz.RowStyles.Add(new RowStyle(SizeType.AutoSize));

            Panel topo = new Panel();
            topo.Dock = DockStyle.Fill;
            topo.BackColor = Cores.Navy;
            topo.Margin = new Padding(0);

            PictureBox pic = new PictureBox();
            pic.Size = new Size(46, 46);
            pic.Location = new Point(24, 15);
            pic.SizeMode = PictureBoxSizeMode.Zoom;
            pic.BackColor = Color.Transparent;
            pic.Image = Recursos.CriarImagemIcone();
            topo.Controls.Add(pic);

            Label titulo = new Label();
            titulo.Text = "Como usar a Integra";
            titulo.AutoSize = true;
            titulo.ForeColor = Color.White;
            titulo.Font = new Font("Segoe UI", 20F, FontStyle.Bold, GraphicsUnit.Point);
            titulo.Location = new Point(88, 18);
            topo.Controls.Add(titulo);

            RichTextBox texto = new RichTextBox();
            texto.Dock = DockStyle.Fill;
            texto.BackColor = Cores.Fundo;
            texto.ForeColor = Cores.Navy;
            texto.BorderStyle = BorderStyle.None;
            texto.ReadOnly = true;
            texto.DetectUrls = false;
            texto.ShortcutsEnabled = true;
            texto.TabStop = false;
            texto.Font = new Font("Segoe UI", 15F, FontStyle.Regular, GraphicsUnit.Point);
            texto.Margin = new Padding(32, 22, 32, 10);
            texto.Text =
                "1. Abra o seu navegador de sempre\r\n" +
                "Use o navegador onde você instalou a Integra (Edge, Chrome, Brave, Opera ou Firefox). Não precisa de outro atalho para abrir o navegador.\r\n\r\n" +
                "2. Clique no botão da Integra\r\n" +
                "No canto de cima do navegador, procure o quadradinho azul com a letra I amarela e clique nele. Se ele não aparecer, clique no ícone de peça de quebra-cabeça (Extensões), procure “Integra — Tecnologia que inclui.” e clique no alfinete.\r\n\r\n" +
                "3. Entre na sua conta\r\n" +
                "Digite seu e-mail e sua senha e clique em Entrar. Se ainda não tem conta, clique em Criar conta e siga as instruções; o primeiro acesso pede para confirmar o e-mail. Se esquecer a senha, clique em “Esqueci minha senha”.\r\n\r\n" +
                "4. Use os botões da Integra\r\n" +
                "Com a conta aberta, use Tamanho da página, Alto contraste, Ler em voz alta, Cursor, Modo de leitura e Restaurar configurações. As mudanças valem para a página que está aberta na aba.\r\n\r\n" +
                "Para instalar em outro navegador\r\n" +
                "Abra o gerenciador Integra (IntegraGerenciador.exe ou o atalho Integra). Na tela inicial, clique no navegador que você também usa para ver o passo a passo. Para voltar à lista, clique em “Voltar aos navegadores”.\r\n\r\n" +
                "No Firefox\r\n" +
                "O Firefox apaga o complemento temporário quando é fechado. Ao abrir o Firefox de novo, abra o gerenciador Integra, clique no Mozilla Firefox e repita os passos.\r\n\r\n" +
                "Para usar em outro site\r\n" +
                "Abra o site normalmente neste mesmo navegador e clique de novo no botão da Integra.";
            Destacar(texto, "1. Abra o seu navegador de sempre");
            Destacar(texto, "2. Clique no botão da Integra");
            Destacar(texto, "3. Entre na sua conta");
            Destacar(texto, "4. Use os botões da Integra");
            Destacar(texto, "Para instalar em outro navegador");
            Destacar(texto, "No Firefox");
            Destacar(texto, "Para usar em outro site");
            texto.Select(0, 0);

            FlowLayoutPanel rodape = new FlowLayoutPanel();
            rodape.Dock = DockStyle.Fill;
            rodape.FlowDirection = FlowDirection.RightToLeft;
            rodape.AutoSize = true;
            rodape.BackColor = Cores.Fundo;
            rodape.Padding = new Padding(24, 4, 24, 18);

            Button fechar = new Button();
            fechar.Text = "Fechar";
            fechar.Size = new Size(190, 54);
            fechar.Margin = new Padding(0);
            fechar.FlatStyle = FlatStyle.Flat;
            fechar.FlatAppearance.BorderSize = 0;
            fechar.BackColor = Cores.Navy;
            fechar.ForeColor = Color.White;
            fechar.Font = new Font("Segoe UI", 16F, FontStyle.Bold, GraphicsUnit.Point);
            fechar.Cursor = Cursors.Hand;
            fechar.FlatAppearance.MouseOverBackColor = Cores.Verde;
            fechar.UseVisualStyleBackColor = false;
            fechar.DialogResult = DialogResult.OK;
            rodape.Controls.Add(fechar);

            raiz.Controls.Add(topo, 0, 0);
            raiz.Controls.Add(texto, 0, 1);
            raiz.Controls.Add(rodape, 0, 2);
            Controls.Add(raiz);

            AcceptButton = fechar;
            CancelButton = fechar;
        }

        private static void Destacar(RichTextBox texto, string trecho)
        {
            int indice = texto.Text.IndexOf(trecho, StringComparison.Ordinal);
            if (indice < 0) return;
            texto.Select(indice, trecho.Length);
            texto.SelectionFont = new Font(texto.Font, FontStyle.Bold);
        }
    }

    internal sealed class FormGuia : Form
    {
        public FormGuia(NavegadorInfo nav)
        {
            Text = "Como instalar no " + nav.Nome;
            StartPosition = FormStartPosition.CenterParent;
            ClientSize = new Size(940, 720);
            MinimumSize = new Size(840, 640);
            BackColor = Cores.Fundo;
            ForeColor = Cores.Navy;
            Font = new Font("Segoe UI", 14F, FontStyle.Regular, GraphicsUnit.Point);
            AutoScaleMode = AutoScaleMode.Dpi;
            AutoScaleDimensions = new SizeF(96F, 96F);
            Icon = Recursos.CriarIcone();

            TableLayoutPanel raiz = new TableLayoutPanel();
            raiz.Dock = DockStyle.Fill;
            raiz.ColumnCount = 1;
            raiz.RowCount = 3;
            raiz.ColumnStyles.Add(new ColumnStyle(SizeType.Percent, 100F));
            raiz.RowStyles.Add(new RowStyle(SizeType.Absolute, 96F));
            raiz.RowStyles.Add(new RowStyle(SizeType.Percent, 100F));
            raiz.RowStyles.Add(new RowStyle(SizeType.AutoSize));

            Panel topo = new Panel();
            topo.Dock = DockStyle.Fill;
            topo.BackColor = Cores.Navy;
            topo.Margin = new Padding(0);

            PictureBox pic = new PictureBox();
            pic.Size = new Size(58, 58);
            pic.Location = new Point(28, 19);
            pic.SizeMode = PictureBoxSizeMode.Zoom;
            pic.BackColor = Color.Transparent;
            pic.Image = Recursos.CriarImagemIcone();
            topo.Controls.Add(pic);

            Label titulo = new Label();
            titulo.Text = "Instalar no " + nav.Nome;
            titulo.AutoSize = true;
            titulo.ForeColor = Color.White;
            titulo.Font = new Font("Segoe UI", 23F, FontStyle.Bold, GraphicsUnit.Point);
            titulo.Location = new Point(104, 26);
            topo.Controls.Add(titulo);

            RichTextBox texto = new RichTextBox();
            texto.Dock = DockStyle.Fill;
            texto.BackColor = Cores.Fundo;
            texto.ForeColor = Cores.Navy;
            texto.BorderStyle = BorderStyle.None;
            texto.ReadOnly = true;
            texto.DetectUrls = false;
            texto.ShortcutsEnabled = true;
            texto.TabStop = false;
            texto.Font = new Font("Segoe UI", 14.5F, FontStyle.Regular, GraphicsUnit.Point);
            texto.Margin = new Padding(32, 20, 32, 6);
            texto.Text = MontarTexto(nav);
            DestacarTitulos(texto);
            texto.Select(0, 0);

            FlowLayoutPanel rodape = new FlowLayoutPanel();
            rodape.Dock = DockStyle.Fill;
            rodape.FlowDirection = FlowDirection.RightToLeft;
            rodape.WrapContents = true;
            rodape.AutoSize = true;
            rodape.BackColor = Cores.Fundo;
            rodape.Padding = new Padding(24, 6, 24, 16);

            Button voltar = new Button();
            voltar.Text = "Voltar aos navegadores";
            voltar.Size = new Size(245, 54);
            voltar.Margin = new Padding(10, 0, 0, 0);
            voltar.FlatStyle = FlatStyle.Flat;
            voltar.FlatAppearance.BorderSize = 0;
            voltar.BackColor = Cores.Navy;
            voltar.ForeColor = Color.White;
            voltar.Font = new Font("Segoe UI", 15F, FontStyle.Bold, GraphicsUnit.Point);
            voltar.Cursor = Cursors.Hand;
            voltar.UseVisualStyleBackColor = false;
            voltar.MouseEnter += delegate { voltar.BackColor = Cores.Verde; };
            voltar.MouseLeave += delegate { voltar.BackColor = Cores.Navy; };
            voltar.DialogResult = DialogResult.OK;
            rodape.Controls.Add(voltar);

            Button pasta = new Button();
            pasta.Text = "Abrir a pasta da extensão";
            pasta.Size = new Size(280, 54);
            pasta.Margin = new Padding(10, 0, 0, 0);
            pasta.FlatStyle = FlatStyle.Flat;
            pasta.FlatAppearance.BorderSize = 2;
            pasta.FlatAppearance.BorderColor = Cores.Navy;
            pasta.BackColor = Cores.Fundo;
            pasta.ForeColor = Cores.Navy;
            pasta.Font = new Font("Segoe UI", 14.5F, FontStyle.Bold, GraphicsUnit.Point);
            pasta.Cursor = Cursors.Hand;
            pasta.UseVisualStyleBackColor = false;
            pasta.MouseEnter += delegate { pasta.BackColor = Cores.Verde; pasta.ForeColor = Color.White; };
            pasta.MouseLeave += delegate { pasta.BackColor = Cores.Fundo; pasta.ForeColor = Cores.Navy; };
            pasta.Click += delegate { Fluxo.AbrirPastaExtensao(); };
            rodape.Controls.Add(pasta);

            raiz.Controls.Add(topo, 0, 0);
            raiz.Controls.Add(texto, 0, 1);
            raiz.Controls.Add(rodape, 0, 2);
            Controls.Add(raiz);

            AcceptButton = voltar;
            CancelButton = voltar;
        }

        private static string MontarTexto(NavegadorInfo nav)
        {
            StringBuilder sb = new StringBuilder();
            string pasta = Config.PastaExtensao;
            sb.Append("Siga os passos abaixo para instalar a Integra no " + nav.Nome + ". Você faz isso uma vez só, à mão. O gerenciador não instala nada no navegador.\r\n\r\n");

            sb.Append("1. Abra o " + nav.Nome + " nas extensões\r\n");
            sb.Append("Digite " + nav.UrlExtensoes + " na barra de endereços do " + nav.Nome + " e aperte Enter.\r\n\r\n");

            if (nav.Id == "firefox")
            {
                sb.Append("2. Clique em Carregar complemento temporário\r\n");
                sb.Append("Na página que abrir, procure “Este Firefox” e clique em “Carregar complemento temporário...”.\r\n\r\n");
                sb.Append("3. Escolha o arquivo manifest.json\r\n");
                sb.Append("Na janela que abrir, entre na pasta " + pasta + " e escolha o arquivo manifest.json. O botão “Abrir a pasta da extensão” abaixo mostra onde ela fica.\r\n\r\n");
                sb.Append("4. Confira se a Integra apareceu\r\n");
                sb.Append("A Integra aparece na lista de complementos temporários. Clique no ícone de peça de quebra-cabeça no alto do Firefox para ver o botão dela.\r\n\r\n");
                sb.Append("Importante\r\n");
                sb.Append("O Firefox apaga complementos temporários quando é fechado. Ao abrir o Firefox de novo, repita estes passos. Para voltar aqui, abra o gerenciador Integra e clique em “Mozilla Firefox”.\r\n");
            }
            else
            {
                sb.Append("2. Ligue o Modo do desenvolvedor\r\n");
                sb.Append("No canto de cima à direita da página, clique em “Modo do desenvolvedor” para o botão ficar azul. No Opera pode aparecer como “Modo do desenvolvedor” no menu lateral.\r\n\r\n");
                sb.Append("3. Clique em “Carregar sem compactação”\r\n");
                if (nav.Id == "opera")
                {
                    sb.Append("No Opera, o botão pode aparecer como “Carregar extensão sem compactação”. ");
                }
                else
                {
                    sb.Append("Também pode aparecer como “Carregar descompactada”. ");
                }
                sb.Append("Na janela que abrir, escolha a pasta " + pasta + " e confirme. O botão “Abrir a pasta da extensão” abaixo mostra onde ela fica.\r\n\r\n");
                sb.Append("4. Fixe o botão da Integra\r\n");
                sb.Append("Clique no ícone de peça de quebra-cabeça (Extensões) no alto do " + nav.Nome + ", procure “Integra — Tecnologia que inclui.” e clique no alfinete. O botão azul com a letra I amarela fica fixo no alto do navegador.\r\n");
            }
            return sb.ToString();
        }

        private static void DestacarTitulos(RichTextBox texto)
        {
            // O RichTextBox guarda o texto com quebras "\n"; por isso a posição
            // avança pelo tamanho real de cada linha, sem contar "\r\n".
            string conteudo = texto.Text;
            int posicao = 0;
            string[] linhas = conteudo.Split('\n');
            for (int i = 0; i < linhas.Length; i++)
            {
                string linha = linhas[i].TrimEnd('\r');
                bool titulo = (linha.Length > 2 && char.IsDigit(linha[0]) && linha[1] == '.')
                    || string.Equals(linha, "Importante", StringComparison.Ordinal);
                if (titulo)
                {
                    texto.Select(posicao, linha.Length);
                    texto.SelectionFont = new Font(texto.Font, FontStyle.Bold);
                }
                posicao += linha.Length + 1;
            }
        }
    }

    internal sealed class FormPrincipal : Form
    {
        private readonly Label lblStatus;
        private readonly Label lblDetalhe;
        private readonly Button btnPasta;
        private readonly Button btnComoUsar;
        private readonly Label lblInfo;
        private readonly Button btnRemover;
        private readonly Panel painelLista;
        private readonly List<NavegadorInfo> navegadores;
        private readonly Dictionary<string, Button> botoes;
        private Label lblVazio;

        public FormPrincipal()
        {
            navegadores = Navegadores.Detectar();
            botoes = new Dictionary<string, Button>(StringComparer.OrdinalIgnoreCase);

            Text = "Integra — Gerenciador";
            StartPosition = FormStartPosition.CenterScreen;
            ClientSize = new Size(920, 700);
            MinimumSize = new Size(840, 660);
            BackColor = Cores.Fundo;
            ForeColor = Cores.Navy;
            Font = new Font("Segoe UI", 14F, FontStyle.Regular, GraphicsUnit.Point);
            AutoScaleMode = AutoScaleMode.Dpi;
            AutoScaleDimensions = new SizeF(96F, 96F);
            Icon = Recursos.CriarIcone();

            TableLayoutPanel raiz = new TableLayoutPanel();
            raiz.Dock = DockStyle.Fill;
            raiz.ColumnCount = 1;
            raiz.RowCount = 2;
            raiz.ColumnStyles.Add(new ColumnStyle(SizeType.Percent, 100F));
            raiz.RowStyles.Add(new RowStyle(SizeType.Absolute, 104F));
            raiz.RowStyles.Add(new RowStyle(SizeType.Percent, 100F));

            Panel banner = new Panel();
            banner.Dock = DockStyle.Fill;
            banner.BackColor = Cores.Navy;
            banner.Margin = new Padding(0);

            PictureBox picIcone = new PictureBox();
            picIcone.Size = new Size(68, 68);
            picIcone.Location = new Point(34, 18);
            picIcone.SizeMode = PictureBoxSizeMode.Zoom;
            picIcone.BackColor = Color.Transparent;
            picIcone.Image = Recursos.CriarImagemIcone();
            banner.Controls.Add(picIcone);

            Label titulo = new Label();
            titulo.Text = "Integra";
            titulo.AutoSize = true;
            titulo.ForeColor = Color.White;
            titulo.Font = new Font("Segoe UI", 29F, FontStyle.Bold, GraphicsUnit.Point);
            titulo.Location = new Point(126, 10);
            banner.Controls.Add(titulo);

            Label slogan = new Label();
            slogan.Text = "Tecnologia que inclui.";
            slogan.AutoSize = true;
            slogan.ForeColor = Cores.CremeClaro;
            slogan.Font = new Font("Segoe UI", 15F, FontStyle.Regular, GraphicsUnit.Point);
            slogan.Location = new Point(129, 65);
            banner.Controls.Add(slogan);

            TableLayoutPanel painel = new TableLayoutPanel();
            painel.Dock = DockStyle.Fill;
            painel.BackColor = Cores.Fundo;
            painel.Padding = new Padding(36, 16, 36, 12);
            painel.ColumnCount = 1;
            painel.RowCount = 6;
            painel.ColumnStyles.Add(new ColumnStyle(SizeType.Percent, 100F));
            painel.RowStyles.Add(new RowStyle(SizeType.AutoSize));
            painel.RowStyles.Add(new RowStyle(SizeType.AutoSize));
            painel.RowStyles.Add(new RowStyle(SizeType.AutoSize));
            painel.RowStyles.Add(new RowStyle(SizeType.Percent, 100F));
            painel.RowStyles.Add(new RowStyle(SizeType.Absolute, 62F));
            painel.RowStyles.Add(new RowStyle(SizeType.AutoSize));

            lblStatus = new Label();
            lblStatus.AutoSize = true;
            lblStatus.Dock = DockStyle.Fill;
            lblStatus.Font = new Font("Segoe UI", 21F, FontStyle.Bold, GraphicsUnit.Point);
            lblStatus.ForeColor = Cores.Navy;
            lblStatus.Margin = new Padding(0, 0, 0, 4);
            lblStatus.Text = "Como instalar a Integra no seu navegador";
            painel.Controls.Add(lblStatus, 0, 0);

            lblDetalhe = new Label();
            lblDetalhe.AutoSize = true;
            lblDetalhe.Dock = DockStyle.Fill;
            lblDetalhe.Font = new Font("Segoe UI", 14.5F, FontStyle.Regular, GraphicsUnit.Point);
            lblDetalhe.ForeColor = Cores.Navy;
            lblDetalhe.Margin = new Padding(0, 0, 0, 10);
            lblDetalhe.Text = "A Integra não instala nada sozinha. Escolha o navegador que você usa para ver o passo a passo. Você pode voltar a esta tela para ver outro navegador.";
            painel.Controls.Add(lblDetalhe, 0, 1);

            Label lblListaTitulo = new Label();
            lblListaTitulo.Text = "Escolha o navegador que você usa";
            lblListaTitulo.AutoSize = true;
            lblListaTitulo.Dock = DockStyle.Fill;
            lblListaTitulo.Font = new Font("Segoe UI", 14F, FontStyle.Bold, GraphicsUnit.Point);
            lblListaTitulo.ForeColor = Cores.Navy;
            lblListaTitulo.Margin = new Padding(0, 0, 0, 4);
            painel.Controls.Add(lblListaTitulo, 0, 2);

            painelLista = new Panel();
            painelLista.Dock = DockStyle.Fill;
            painelLista.BackColor = Color.White;
            painelLista.BorderStyle = BorderStyle.FixedSingle;
            painelLista.AutoScroll = true;
            painelLista.Margin = new Padding(0, 0, 0, 6);
            painelLista.Resize += delegate { AjustarLista(); };
            painel.Controls.Add(painelLista, 0, 3);

            TableLayoutPanel aux = new TableLayoutPanel();
            aux.Dock = DockStyle.Fill;
            aux.ColumnCount = 2;
            aux.RowCount = 1;
            aux.ColumnStyles.Add(new ColumnStyle(SizeType.Percent, 50F));
            aux.ColumnStyles.Add(new ColumnStyle(SizeType.Percent, 50F));
            aux.RowStyles.Add(new RowStyle(SizeType.Percent, 100F));
            aux.Margin = new Padding(0, 0, 0, 6);

            btnPasta = CriarBotaoSecundario("Abrir a pasta da extensão");
            btnPasta.Margin = new Padding(0, 0, 6, 0);
            btnPasta.Click += delegate { Fluxo.AbrirPastaExtensao(); };
            aux.Controls.Add(btnPasta, 0, 0);

            btnComoUsar = CriarBotaoSecundario("Como usar a Integra");
            btnComoUsar.Margin = new Padding(6, 0, 0, 0);
            btnComoUsar.Click += delegate
            {
                using (FormInstrucoes instrucoes = new FormInstrucoes())
                {
                    instrucoes.ShowDialog(this);
                }
            };
            aux.Controls.Add(btnComoUsar, 1, 0);
            painel.Controls.Add(aux, 0, 4);

            TableLayoutPanel rodape = new TableLayoutPanel();
            rodape.Dock = DockStyle.Fill;
            rodape.AutoSize = true;
            rodape.ColumnCount = 2;
            rodape.RowCount = 1;
            rodape.ColumnStyles.Add(new ColumnStyle(SizeType.Percent, 100F));
            rodape.ColumnStyles.Add(new ColumnStyle(SizeType.AutoSize));
            rodape.RowStyles.Add(new RowStyle(SizeType.AutoSize));
            rodape.Margin = new Padding(0);

            lblInfo = new Label();
            lblInfo.AutoSize = true;
            lblInfo.Dock = DockStyle.Fill;
            lblInfo.Font = new Font("Segoe UI", 11F, FontStyle.Regular, GraphicsUnit.Point);
            lblInfo.ForeColor = Cores.Suave;
            lblInfo.Margin = new Padding(0, 0, 12, 0);
            lblInfo.Text = "Funciona com Edge, Chrome, Brave, Opera e Firefox. A instalação é feita por você, à mão, em cada navegador.";
            rodape.Controls.Add(lblInfo, 0, 0);

            btnRemover = new Button();
            btnRemover.Text = "Remover a Integra";
            btnRemover.AutoSize = true;
            btnRemover.FlatStyle = FlatStyle.Flat;
            btnRemover.FlatAppearance.BorderSize = 0;
            btnRemover.BackColor = Cores.Fundo;
            btnRemover.ForeColor = Cores.Suave;
            btnRemover.Font = new Font("Segoe UI", 11.5F, FontStyle.Underline, GraphicsUnit.Point);
            btnRemover.Cursor = Cursors.Hand;
            btnRemover.UseVisualStyleBackColor = false;
            btnRemover.Anchor = AnchorStyles.Right | AnchorStyles.Top;
            btnRemover.Margin = new Padding(0);
            btnRemover.Click += delegate { Remover(); };
            rodape.Controls.Add(btnRemover, 1, 0);
            painel.Controls.Add(rodape, 0, 5);

            raiz.Controls.Add(banner, 0, 0);
            raiz.Controls.Add(painel, 0, 1);
            Controls.Add(raiz);

            MontarListaNavegadores();
        }

        private static Button CriarBotaoSecundario(string texto)
        {
            Button botao = new Button();
            botao.Text = texto;
            botao.Dock = DockStyle.Fill;
            botao.FlatStyle = FlatStyle.Flat;
            botao.FlatAppearance.BorderSize = 2;
            botao.FlatAppearance.BorderColor = Cores.Navy;
            botao.BackColor = Cores.Fundo;
            botao.ForeColor = Cores.Navy;
            botao.Font = new Font("Segoe UI", 14.5F, FontStyle.Bold, GraphicsUnit.Point);
            botao.Cursor = Cursors.Hand;
            botao.UseVisualStyleBackColor = false;
            botao.MouseEnter += delegate
            {
                if (botao.Enabled)
                {
                    botao.BackColor = Cores.Verde;
                    botao.ForeColor = Color.White;
                }
            };
            botao.MouseLeave += delegate
            {
                botao.BackColor = Cores.Fundo;
                botao.ForeColor = Cores.Navy;
            };
            return botao;
        }

        private void MontarListaNavegadores()
        {
            painelLista.Controls.Clear();
            botoes.Clear();
            lblVazio = null;

            if (navegadores.Count == 0)
            {
                lblVazio = new Label();
                lblVazio.Text = "Não encontrei Edge, Chrome, Brave, Opera nem Firefox neste computador. Instale um navegador e abra o gerenciador de novo. Se precisar, baixe o Microsoft Edge no site microsoft.com/edge.";
                lblVazio.Font = new Font("Segoe UI", 14.5F, FontStyle.Regular, GraphicsUnit.Point);
                lblVazio.ForeColor = Cores.Navy;
                lblVazio.AutoSize = false;
                lblVazio.BackColor = Color.Transparent;
                painelLista.Controls.Add(lblVazio);

                AjustarLista();
                return;
            }

            for (int i = 0; i < navegadores.Count; i++)
            {
                NavegadorInfo nav = navegadores[i];
                Button botao = new Button();
                botao.Text = nav.Nome + " — ver passo a passo";
                botao.Tag = nav;
                botao.TextAlign = ContentAlignment.MiddleLeft;
                botao.Padding = new Padding(16, 0, 12, 0);
                botao.FlatStyle = FlatStyle.Flat;
                botao.FlatAppearance.BorderSize = 2;
                botao.FlatAppearance.BorderColor = Cores.Navy;
                botao.BackColor = Color.White;
                botao.ForeColor = Cores.Navy;
                botao.Font = new Font("Segoe UI", 16F, FontStyle.Bold, GraphicsUnit.Point);
                botao.Cursor = Cursors.Hand;
                botao.UseVisualStyleBackColor = false;
                botao.MouseEnter += delegate
                {
                    botao.BackColor = Cores.Verde;
                    botao.ForeColor = Color.White;
                };
                botao.MouseLeave += delegate
                {
                    botao.BackColor = Color.White;
                    botao.ForeColor = Cores.Navy;
                };
                botao.Click += delegate { AbrirGuia(nav); };
                botoes[nav.Id] = botao;
                painelLista.Controls.Add(botao);
            }
            AjustarLista();
        }

        private void AjustarLista()
        {
            int largura = painelLista.ClientSize.Width;
            if (lblVazio != null)
            {
                lblVazio.Location = new Point(14, 12);
                lblVazio.Size = new Size(Math.Max(120, largura - 34), 120);
                return;
            }
            int y = 8;
            for (int i = 0; i < navegadores.Count; i++)
            {
                Button botao;
                if (!botoes.TryGetValue(navegadores[i].Id, out botao)) continue;
                botao.Location = new Point(8, y);
                botao.Size = new Size(Math.Max(200, largura - 18), 54);
                y += 62;
            }
        }

        private void AbrirGuia(NavegadorInfo nav)
        {
            using (FormGuia guia = new FormGuia(nav))
            {
                guia.ShowDialog(this);
            }
            Button botao;
            if (botoes.TryGetValue(nav.Id, out botao)) botao.Focus();
        }

        private void Remover()
        {
            DialogResult resposta = MessageBox.Show(
                this,
                "Remover a Integra deste computador?\r\n\r\nOs atalhos e a pasta da Integra serão apagados. Os seus navegadores e os seus outros arquivos não são alterados.",
                "Remover a Integra",
                MessageBoxButtons.YesNo,
                MessageBoxIcon.Question,
                MessageBoxDefaultButton.Button2);
            if (resposta != DialogResult.Yes) return;
            try
            {
                Remocao.Remover();
                MessageBox.Show(this, "A Integra foi removida deste computador. Se você instalou a extensão à mão em algum navegador, remova-a também pela página de extensões do navegador.", "Integra", MessageBoxButtons.OK, MessageBoxIcon.Information);
                Close();
            }
            catch (Exception ex)
            {
                MessageBox.Show(this, Mensagens.Explicar(ex), "Integra", MessageBoxButtons.OK, MessageBoxIcon.Warning);
            }
        }
    }

    internal static class Program
    {
        [STAThread]
        private static int Main(string[] args)
        {
            // O argumento --abrir de versões antigas continua abrindo a mesma tela
            // inicial com a lista de navegadores e o passo a passo manual.
            Application.EnableVisualStyles();
            Application.SetCompatibleTextRenderingDefault(false);

            try
            {
                Fluxo.GarantirArquivos();
            }
            catch (Exception ex)
            {
                MessageBox.Show(Mensagens.Explicar(ex), "Integra", MessageBoxButtons.OK, MessageBoxIcon.Warning);
                return 1;
            }

            Application.Run(new FormPrincipal());
            return 0;
        }
    }
}
