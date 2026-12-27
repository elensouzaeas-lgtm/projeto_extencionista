using System;
using System.Collections.Generic;
using System.ComponentModel;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.IO.Compression;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using System.Text;
using System.Threading;
using System.Web.Script.Serialization;
using System.Windows.Forms;
using Microsoft.Win32;
using Timer = System.Windows.Forms.Timer;

[assembly: AssemblyTitle("Gerenciador Integra")]
[assembly: AssemblyDescription("Instala e abre a extensão Integra no Microsoft Edge")]
[assembly: AssemblyCompany("Integra")]
[assembly: AssemblyProduct("Integra — Tecnologia que inclui.")]
[assembly: AssemblyVersion("1.0.0.0")]
[assembly: AssemblyFileVersion("1.0.0.0")]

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
            return "Algo deu errado ao preparar a Integra. Feche o navegador aberto pelo atalho Integra e tente de novo. Detalhe: " + ex.Message;
        }
    }

    internal static class Config
    {
        public const string VersaoGerenciador = "1.0.0";
        public const string VersaoExtensao = "2.0.0";
        public const string UrlBoasVindasPadrao = "https://elensouzaeas-lgtm.github.io/projeto_extencionista/gerenciador/boas-vindas.html";

        public static string UrlBoasVindas
        {
            get
            {
                string valor = Environment.GetEnvironmentVariable("INTEGRA_GERENCIADOR_URL");
                if (string.IsNullOrEmpty(valor)) return UrlBoasVindasPadrao;
                return valor;
            }
        }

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
        public static string PastaNavegador { get { return Path.Combine(PastaLocal, "Navegador"); } }
        public static string CaminhoExeInstalado { get { return Path.Combine(PastaLocal, "IntegraGerenciador.exe"); } }
        public static string CaminhoIcone { get { return Path.Combine(PastaLocal, "Integra.ico"); } }
        public static string CaminhoIconePng { get { return Path.Combine(PastaLocal, "icone.png"); } }
        public static string CaminhoBoasVindasLocal { get { return Path.Combine(PastaLocal, "boas-vindas.html"); } }
        public static string CaminhoSelo { get { return Path.Combine(PastaLocal, "versao.txt"); } }

        public static string CaminhoPreferencias
        {
            get { return Path.Combine(Path.Combine(PastaNavegador, "Default"), "Preferences"); }
        }

        public static string CaminhoPreferenciasSeguras
        {
            get { return Path.Combine(Path.Combine(PastaNavegador, "Default"), "Secure Preferences"); }
        }

        public static string CaminhoBackupPreferencias
        {
            get { return Path.Combine(Path.Combine(PastaNavegador, "Default"), "Preferences.integra.bak"); }
        }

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

        public static string CalcularIdExtensao(string caminhoExtensao)
        {
            byte[] bytes = Encoding.Unicode.GetBytes(caminhoExtensao);
            using (SHA256 sha = SHA256.Create())
            {
                byte[] hash = sha.ComputeHash(bytes);
                StringBuilder sb = new StringBuilder(32);
                for (int i = 0; i < 16; i++)
                {
                    int valor = hash[i];
                    sb.Append((char)('a' + ((valor >> 4) & 0x0F)));
                    sb.Append((char)('a' + (valor & 0x0F)));
                }
                return sb.ToString();
            }
        }

        public static string LocalizarEdge()
        {
            string pf86 = Environment.GetFolderPath(Environment.SpecialFolder.ProgramFilesX86);
            string pf = Environment.GetFolderPath(Environment.SpecialFolder.ProgramFiles);
            string local = Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);

            string[] candidatos = new string[]
            {
                string.IsNullOrEmpty(pf86) ? null : Path.Combine(pf86, @"Microsoft\Edge\Application\msedge.exe"),
                string.IsNullOrEmpty(pf) ? null : Path.Combine(pf, @"Microsoft\Edge\Application\msedge.exe"),
                string.IsNullOrEmpty(local) ? null : Path.Combine(local, @"Microsoft\Edge\Application\msedge.exe")
            };
            foreach (string caminho in candidatos)
            {
                if (!string.IsNullOrEmpty(caminho) && File.Exists(caminho)) return caminho;
            }

            string registro = LerRegistro(@"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\msedge.exe");
            if (!string.IsNullOrEmpty(registro))
            {
                registro = registro.Trim().Trim('"');
                if (File.Exists(registro)) return registro;
            }
            return null;
        }

        private static string LerRegistro(string chave)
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

    internal sealed class Fluxo
    {
        private readonly Action<string> progresso;

        public Fluxo(Action<string> progresso)
        {
            this.progresso = progresso;
        }

        private void Avisar(string texto)
        {
            Action<string> retorno = progresso;
            if (retorno != null) retorno(texto);
        }

        public static bool EstaInstalado()
        {
            return File.Exists(Config.CaminhoExeInstalado)
                && File.Exists(Path.Combine(Config.PastaExtensao, "manifest.json"))
                && File.Exists(Config.CaminhoAtalhoDesktop);
        }

        public void PrepararEIniciar()
        {
            string edge = Recursos.LocalizarEdge();
            if (string.IsNullOrEmpty(edge))
            {
                throw new ErroAmigavel("Não encontrei o Microsoft Edge neste computador. Ele já vem instalado no Windows 10 e 11. Instale o Edge pelo site da Microsoft e abra este gerenciador de novo.");
            }

            Avisar("Copiando os arquivos da Integra...");
            Directory.CreateDirectory(Config.PastaLocal);
            PrepararArquivos();

            Avisar("Criando o atalho Integra...");
            CriarAtalhos();

            Avisar("Preparando o navegador...");
            PrepararNavegador(edge);

            Avisar("Abrindo o Microsoft Edge...");
            AbrirNavegador(edge);
        }

        private void PrepararArquivos()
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
                    throw new ErroAmigavel("Não consegui copiar os arquivos da Integra. Se a janela do navegador aberta pelo atalho Integra estiver aberta, feche-a e tente de novo. (" + ex.Message + ")");
                }
                catch (UnauthorizedAccessException ex)
                {
                    throw new ErroAmigavel("Não consegui copiar os arquivos da Integra. Feche o navegador aberto pelo atalho Integra e tente de novo. (" + ex.Message + ")");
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

        private void CriarAtalhos()
        {
            string exe = Config.CaminhoExeInstalado;
            if (!File.Exists(exe)) throw new ErroAmigavel("O gerenciador não foi copiado para a pasta da Integra. Abra o arquivo IntegraGerenciador.exe de novo.");
            try
            {
                CriarAtalho(Config.CaminhoAtalhoDesktop, exe, "--abrir", Config.PastaLocal, Config.CaminhoIcone, "Abrir a Integra");
            }
            catch (Exception ex)
            {
                throw new ErroAmigavel("Não consegui criar o atalho Integra na área de trabalho. (" + ex.Message + ")");
            }
            try
            {
                CriarAtalho(Config.CaminhoAtalhoMenuIniciar, exe, "--abrir", Config.PastaLocal, Config.CaminhoIcone, "Abrir a Integra");
            }
            catch
            {
                // O atalho do menu Iniciar é opcional.
            }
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

        private void PrepararNavegador(string edge)
        {
            Directory.CreateDirectory(Config.PastaNavegador);
            string id = Recursos.CalcularIdExtensao(Config.PastaExtensao);
            bool registrada = ArquivoContem(Config.CaminhoPreferenciasSeguras, id);
            if (!registrada)
            {
                InicializarPerfil(edge);
            }
            Fixar(id);
            AjustarNomeNoLocalState();
        }

        private static void AjustarNomeNoLocalState()
        {
            string caminho = Path.Combine(Config.PastaNavegador, "Local State");
            if (!File.Exists(caminho)) return;
            try
            {
                JavaScriptSerializer serializador = new JavaScriptSerializer();
                serializador.MaxJsonLength = int.MaxValue;
                Dictionary<string, object> raiz = serializador.DeserializeObject(File.ReadAllText(caminho, Encoding.UTF8)) as Dictionary<string, object>;
                if (raiz == null) return;
                Dictionary<string, object> perfil = ObterDicionario(raiz, "profile");
                Dictionary<string, object> cache = ObterDicionario(perfil, "info_cache");
                Dictionary<string, object> padrao = ObterDicionario(cache, "Default");
                if (padrao.Count == 0) return;
                object nome;
                object marca;
                if (padrao.TryGetValue("name", out nome) && nome != null && nome.ToString() == "Integra"
                    && padrao.TryGetValue("is_using_default_name", out marca) && marca is bool && !(bool)marca)
                {
                    return;
                }
                padrao["name"] = "Integra";
                padrao["is_using_default_name"] = false;
                cache["Default"] = padrao;
                perfil["info_cache"] = cache;
                raiz["profile"] = perfil;
                File.WriteAllText(caminho, serializador.Serialize(raiz), new UTF8Encoding(false));
            }
            catch
            {
                // O nome do perfil é só cosmético; se não der para mudar, o navegador abre do mesmo jeito.
            }
        }

        private static bool ArquivoContem(string caminho, string texto)
        {
            try
            {
                if (!File.Exists(caminho)) return false;
                return File.ReadAllText(caminho, Encoding.UTF8).IndexOf(texto, StringComparison.OrdinalIgnoreCase) >= 0;
            }
            catch
            {
                return false;
            }
        }

        private void InicializarPerfil(string edge)
        {
            Avisar("Preparando o navegador. Na primeira vez, isso leva alguns segundos...");
            string id = Recursos.CalcularIdExtensao(Config.PastaExtensao);
            string args = "--headless=new --disable-gpu --no-first-run --no-default-browser-check --disable-sync --dump-dom "
                + "--user-data-dir=" + Recursos.Aspas(Config.PastaNavegador)
                + " --load-extension=" + Recursos.Aspas(Config.PastaExtensao)
                + " about:blank";

            for (int tentativa = 0; tentativa < 2; tentativa++)
            {
                try
                {
                    ProcessStartInfo psi = new ProcessStartInfo(edge, args);
                    psi.UseShellExecute = false;
                    psi.CreateNoWindow = true;
                    psi.RedirectStandardOutput = true;
                    psi.RedirectStandardError = true;
                    psi.WorkingDirectory = Config.PastaLocal;
                    using (Process processo = Process.Start(psi))
                    {
                        if (processo != null)
                        {
                            processo.OutputDataReceived += delegate { };
                            processo.ErrorDataReceived += delegate { };
                            processo.BeginOutputReadLine();
                            processo.BeginErrorReadLine();
                            if (!processo.WaitForExit(45000))
                            {
                                try { processo.Kill(); } catch { }
                            }
                            else
                            {
                                processo.WaitForExit();
                            }
                        }
                    }
                }
                catch
                {
                    // Se o Edge não conseguir iniciar escondido, a janela normal ainda carrega a extensão.
                }
                Thread.Sleep(1200);
                if (ArquivoContem(Config.CaminhoPreferenciasSeguras, id)) break;
            }
        }

        private static void Fixar(string id)
        {
            string pref = Config.CaminhoPreferencias;
            string pasta = Path.GetDirectoryName(pref);
            if (!string.IsNullOrEmpty(pasta)) Directory.CreateDirectory(pasta);

            JavaScriptSerializer serializador = new JavaScriptSerializer();
            serializador.MaxJsonLength = int.MaxValue;

            Dictionary<string, object> raiz;
            bool existia = File.Exists(pref);
            if (existia)
            {
                try
                {
                    string bruto = File.ReadAllText(pref, Encoding.UTF8);
                    raiz = serializador.DeserializeObject(bruto) as Dictionary<string, object>;
                    if (raiz == null) raiz = new Dictionary<string, object>();
                }
                catch (Exception ex)
                {
                    throw new ErroAmigavel("Não consegui ajustar as preferências do navegador da Integra. (" + ex.Message + ")");
                }
            }
            else
            {
                raiz = new Dictionary<string, object>();
            }

            bool pinoMudou = GarantirPino(raiz, id);
            bool nomeMudou = GarantirNomePerfil(raiz);
            if (existia && !pinoMudou && !nomeMudou) return;

            try
            {
                if (existia && !File.Exists(Config.CaminhoBackupPreferencias))
                {
                    File.Copy(pref, Config.CaminhoBackupPreferencias, false);
                }
                File.WriteAllText(pref, serializador.Serialize(raiz), new UTF8Encoding(false));
            }
            catch (Exception ex)
            {
                throw new ErroAmigavel("Não consegui salvar as preferências do navegador da Integra. (" + ex.Message + ")");
            }
        }

        private static bool GarantirPino(Dictionary<string, object> raiz, string id)
        {
            Dictionary<string, object> extensoes = ObterDicionario(raiz, "extensions");
            List<object> pinos = new List<object>();
            object atual;
            if (extensoes.TryGetValue("pinned_extensions", out atual) && atual != null)
            {
                object[] vetor = atual as object[];
                if (vetor != null)
                {
                    for (int i = 0; i < vetor.Length; i++) pinos.Add(vetor[i]);
                }
                else
                {
                    System.Collections.IEnumerable lista = atual as System.Collections.IEnumerable;
                    if (lista != null && !(atual is string))
                    {
                        foreach (object item in lista) pinos.Add(item);
                    }
                }
            }
            for (int i = 0; i < pinos.Count; i++)
            {
                if (pinos[i] != null && string.Equals(pinos[i].ToString(), id, StringComparison.Ordinal)) return false;
            }
            pinos.Add(id);
            extensoes["pinned_extensions"] = pinos.ToArray();
            raiz["extensions"] = extensoes;
            return true;
        }

        private static bool GarantirNomePerfil(Dictionary<string, object> raiz)
        {
            Dictionary<string, object> perfil = ObterDicionario(raiz, "profile");
            object nome;
            if (perfil.TryGetValue("name", out nome) && nome != null && nome.ToString() == "Integra") return false;
            perfil["name"] = "Integra";
            raiz["profile"] = perfil;
            return true;
        }

        private static Dictionary<string, object> ObterDicionario(Dictionary<string, object> pai, string chave)
        {
            object valor;
            if (!pai.TryGetValue(chave, out valor) || valor == null) return new Dictionary<string, object>();
            Dictionary<string, object> direto = valor as Dictionary<string, object>;
            if (direto != null) return direto;
            System.Collections.IDictionary antigo = valor as System.Collections.IDictionary;
            if (antigo != null)
            {
                Dictionary<string, object> novo = new Dictionary<string, object>();
                foreach (System.Collections.DictionaryEntry entrada in antigo)
                {
                    if (entrada.Key != null) novo[entrada.Key.ToString()] = entrada.Value;
                }
                return novo;
            }
            return new Dictionary<string, object>();
        }

        private void AbrirNavegador(string edge)
        {
            Directory.CreateDirectory(Config.PastaNavegador);
            string args = "--user-data-dir=" + Recursos.Aspas(Config.PastaNavegador)
                + " --load-extension=" + Recursos.Aspas(Config.PastaExtensao)
                + " --no-first-run --no-default-browser-check --disable-sync --new-window "
                + Recursos.Aspas(Config.UrlBoasVindas);
            try
            {
                ProcessStartInfo psi = new ProcessStartInfo(edge, args);
                psi.UseShellExecute = true;
                psi.WindowStyle = ProcessWindowStyle.Maximized;
                psi.WorkingDirectory = Config.PastaLocal;
                Process processo = Process.Start(psi);
                if (processo == null)
                {
                    throw new ErroAmigavel("Não consegui abrir o Microsoft Edge. Tente pelo atalho Integra da área de trabalho.");
                }
            }
            catch (ErroAmigavel)
            {
                throw;
            }
            catch (Exception ex)
            {
                throw new ErroAmigavel("Não consegui abrir o Microsoft Edge. Tente pelo atalho Integra da área de trabalho. (" + ex.Message + ")");
            }
        }
    }

    internal static class Remocao
    {
        public static void Remover()
        {
            try
            {
                if (Directory.Exists(Config.PastaExtensao)) Directory.Delete(Config.PastaExtensao, true);
                if (Directory.Exists(Config.PastaNavegador)) Directory.Delete(Config.PastaNavegador, true);

                ApagarArquivo(Config.CaminhoAtalhoDesktop);
                ApagarArquivo(Config.CaminhoAtalhoMenuIniciar);
                ApagarArquivo(Config.CaminhoIcone);
                ApagarArquivo(Config.CaminhoIconePng);
                ApagarArquivo(Config.CaminhoBoasVindasLocal);
                ApagarArquivo(Config.CaminhoSelo);

                bool rodandoInstalado = MesmoCaminho(Assembly.GetExecutingAssembly().Location, Config.CaminhoExeInstalado);
                if (rodandoInstalado)
                {
                    AgendarLimpezaPasta();
                }
                else
                {
                    ApagarArquivo(Config.CaminhoExeInstalado);
                    if (Directory.Exists(Config.PastaLocal))
                    {
                        if (Directory.GetFileSystemEntries(Config.PastaLocal).Length == 0) Directory.Delete(Config.PastaLocal);
                        else AgendarLimpezaPasta();
                    }
                }
            }
            catch (IOException ex)
            {
                throw new ErroAmigavel("Não consegui remover tudo. Feche a janela do navegador aberta pelo atalho Integra e tente de novo. (" + ex.Message + ")");
            }
            catch (UnauthorizedAccessException ex)
            {
                throw new ErroAmigavel("Não consegui remover tudo. Feche a janela do navegador aberta pelo atalho Integra e tente de novo. (" + ex.Message + ")");
            }
        }

        private static bool MesmoCaminho(string a, string b)
        {
            return string.Equals(Path.GetFullPath(a), Path.GetFullPath(b), StringComparison.OrdinalIgnoreCase);
        }

        private static void ApagarArquivo(string caminho)
        {
            if (!File.Exists(caminho)) return;
            try { File.SetAttributes(caminho, FileAttributes.Normal); } catch { }
            File.Delete(caminho);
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
            ClientSize = new Size(880, 690);
            MinimumSize = new Size(720, 560);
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
                "1. Abra o navegador pelo atalho Integra\r\n" +
                "Na área de trabalho, dê dois cliques no ícone azul com A+. O Microsoft Edge abre já com a Integra pronta.\r\n\r\n" +
                "2. Clique no botão A+ do navegador\r\n" +
                "No canto de cima do navegador, procure o quadradinho azul com A+ amarelo e clique nele. Se ele não aparecer, clique no ícone de peça de quebra-cabeça (Extensões), procure “Integra — Tecnologia que inclui.” e clique no alfinete.\r\n\r\n" +
                "3. Entre na sua conta\r\n" +
                "Digite seu e-mail e sua senha e clique em Entrar. Se ainda não tem conta, clique em Criar conta e siga as instruções; o primeiro acesso pede para confirmar o e-mail. Se esquecer a senha, clique em “Esqueci minha senha”.\r\n\r\n" +
                "4. Use os botões da Integra\r\n" +
                "Com a conta aberta, use Tamanho da página, Alto contraste, Ler em voz alta, Cursor, Modo de leitura e Restaurar configurações. As mudanças valem para a página que está aberta na aba.\r\n\r\n" +
                "Para usar em outro site\r\n" +
                "Abra o site normalmente neste mesmo navegador e clique de novo no botão A+. Para abrir o navegador da Integra outra vez, use sempre o atalho Integra da área de trabalho.";
            Destacar(texto, "1. Abra o navegador pelo atalho Integra");
            Destacar(texto, "2. Clique no botão A+ do navegador");
            Destacar(texto, "3. Entre na sua conta");
            Destacar(texto, "4. Use os botões da Integra");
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

    internal sealed class FormPrincipal : Form
    {
        private readonly Label lblStatus;
        private readonly Label lblDetalhe;
        private readonly Button btnPrincipal;
        private readonly Button btnComoUsar;
        private readonly Label lblInfo;
        private readonly Button btnRemover;
        private readonly Timer timerFechar;
        private BackgroundWorker worker;
        private bool ocupado;
        private bool instalado;

        public FormPrincipal()
        {
            instalado = Fluxo.EstaInstalado();

            Text = "Integra — Gerenciador";
            StartPosition = FormStartPosition.CenterScreen;
            ClientSize = new Size(900, 650);
            MinimumSize = new Size(780, 620);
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
            raiz.RowStyles.Add(new RowStyle(SizeType.Absolute, 122F));
            raiz.RowStyles.Add(new RowStyle(SizeType.Percent, 100F));

            Panel banner = new Panel();
            banner.Dock = DockStyle.Fill;
            banner.BackColor = Cores.Navy;
            banner.Margin = new Padding(0);

            PictureBox picIcone = new PictureBox();
            picIcone.Size = new Size(74, 74);
            picIcone.Location = new Point(36, 24);
            picIcone.SizeMode = PictureBoxSizeMode.Zoom;
            picIcone.BackColor = Color.Transparent;
            picIcone.Image = Recursos.CriarImagemIcone();
            banner.Controls.Add(picIcone);

            Label titulo = new Label();
            titulo.Text = "Integra";
            titulo.AutoSize = true;
            titulo.ForeColor = Color.White;
            titulo.Font = new Font("Segoe UI", 30F, FontStyle.Bold, GraphicsUnit.Point);
            titulo.Location = new Point(132, 16);
            banner.Controls.Add(titulo);

            Label slogan = new Label();
            slogan.Text = "Tecnologia que inclui.";
            slogan.AutoSize = true;
            slogan.ForeColor = Cores.CremeClaro;
            slogan.Font = new Font("Segoe UI", 15F, FontStyle.Regular, GraphicsUnit.Point);
            slogan.Location = new Point(135, 74);
            banner.Controls.Add(slogan);

            TableLayoutPanel painel = new TableLayoutPanel();
            painel.Dock = DockStyle.Fill;
            painel.BackColor = Cores.Fundo;
            painel.Padding = new Padding(40, 28, 40, 16);
            painel.ColumnCount = 1;
            painel.RowCount = 6;
            painel.ColumnStyles.Add(new ColumnStyle(SizeType.Percent, 100F));
            painel.RowStyles.Add(new RowStyle(SizeType.AutoSize));
            painel.RowStyles.Add(new RowStyle(SizeType.AutoSize));
            painel.RowStyles.Add(new RowStyle(SizeType.Percent, 100F));
            painel.RowStyles.Add(new RowStyle(SizeType.AutoSize));
            painel.RowStyles.Add(new RowStyle(SizeType.AutoSize));
            painel.RowStyles.Add(new RowStyle(SizeType.AutoSize));

            lblStatus = new Label();
            lblStatus.AutoSize = true;
            lblStatus.Dock = DockStyle.Fill;
            lblStatus.Font = new Font("Segoe UI", 23F, FontStyle.Bold, GraphicsUnit.Point);
            lblStatus.ForeColor = Cores.Navy;
            lblStatus.Margin = new Padding(0, 0, 0, 10);
            painel.Controls.Add(lblStatus, 0, 0);

            lblDetalhe = new Label();
            lblDetalhe.AutoSize = true;
            lblDetalhe.Dock = DockStyle.Fill;
            lblDetalhe.Font = new Font("Segoe UI", 15.5F, FontStyle.Regular, GraphicsUnit.Point);
            lblDetalhe.ForeColor = Cores.Navy;
            lblDetalhe.Margin = new Padding(0, 0, 0, 0);
            painel.Controls.Add(lblDetalhe, 0, 1);

            btnPrincipal = new Button();
            btnPrincipal.Dock = DockStyle.Fill;
            btnPrincipal.Height = 84;
            btnPrincipal.Margin = new Padding(0, 10, 0, 12);
            btnPrincipal.Font = new Font("Segoe UI", 22F, FontStyle.Bold, GraphicsUnit.Point);
            btnPrincipal.FlatStyle = FlatStyle.Flat;
            btnPrincipal.FlatAppearance.BorderSize = 0;
            btnPrincipal.FlatAppearance.MouseOverBackColor = Cores.Verde;
            btnPrincipal.FlatAppearance.MouseDownBackColor = Cores.NavyEscuro;
            btnPrincipal.BackColor = Cores.Navy;
            btnPrincipal.ForeColor = Color.White;
            btnPrincipal.Cursor = Cursors.Hand;
            btnPrincipal.UseVisualStyleBackColor = false;
            btnPrincipal.Click += delegate { IniciarFluxo(); };
            painel.Controls.Add(btnPrincipal, 0, 3);

            btnComoUsar = new Button();
            btnComoUsar.Dock = DockStyle.Fill;
            btnComoUsar.Height = 58;
            btnComoUsar.Margin = new Padding(0, 0, 0, 14);
            btnComoUsar.Text = "Como usar a Integra";
            btnComoUsar.Font = new Font("Segoe UI", 16.5F, FontStyle.Bold, GraphicsUnit.Point);
            btnComoUsar.FlatStyle = FlatStyle.Flat;
            btnComoUsar.FlatAppearance.BorderSize = 2;
            btnComoUsar.FlatAppearance.BorderColor = Cores.Navy;
            btnComoUsar.BackColor = Cores.Fundo;
            btnComoUsar.ForeColor = Cores.Navy;
            btnComoUsar.Cursor = Cursors.Hand;
            btnComoUsar.UseVisualStyleBackColor = false;
            btnComoUsar.MouseEnter += delegate
            {
                if (!ocupado)
                {
                    btnComoUsar.BackColor = Cores.Verde;
                    btnComoUsar.ForeColor = Color.White;
                }
            };
            btnComoUsar.MouseLeave += delegate
            {
                btnComoUsar.BackColor = Cores.Fundo;
                btnComoUsar.ForeColor = Cores.Navy;
            };
            btnComoUsar.Click += delegate
            {
                if (ocupado) return;
                using (FormInstrucoes instrucoes = new FormInstrucoes())
                {
                    instrucoes.ShowDialog(this);
                }
            };
            painel.Controls.Add(btnComoUsar, 0, 4);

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
            lblInfo.Font = new Font("Segoe UI", 11.5F, FontStyle.Regular, GraphicsUnit.Point);
            lblInfo.ForeColor = Cores.Suave;
            lblInfo.Margin = new Padding(0, 0, 12, 0);
            lblInfo.Text = "Funciona com o Microsoft Edge, que já vem no Windows 10 e 11. Os dados da Integra ficam guardados só neste computador.";
            rodape.Controls.Add(lblInfo, 0, 0);

            btnRemover = new Button();
            btnRemover.Text = "Remover a Integra";
            btnRemover.AutoSize = true;
            btnRemover.FlatStyle = FlatStyle.Flat;
            btnRemover.FlatAppearance.BorderSize = 0;
            btnRemover.FlatAppearance.MouseOverBackColor = Cores.Fundo;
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

            timerFechar = new Timer();
            timerFechar.Interval = 1900;
            timerFechar.Tick += delegate
            {
                timerFechar.Stop();
                Close();
            };

            AtualizarTela();
        }

        private void AtualizarTela()
        {
            instalado = Fluxo.EstaInstalado();
            lblStatus.ForeColor = Cores.Navy;
            if (instalado)
            {
                lblStatus.Text = "A Integra já está instalada neste computador.";
                lblDetalhe.Text = "Clique no botão abaixo para abrir o Microsoft Edge com a Integra pronta. No canto de cima do navegador, clique no botão azul com A+ para entrar na sua conta.";
                btnPrincipal.Text = "Abrir a Integra";
            }
            else
            {
                lblStatus.Text = "A Integra ainda não está instalada neste computador.";
                lblDetalhe.Text = "Clique no botão abaixo. Em poucos segundos, o gerenciador instala a extensão, cria o atalho Integra na área de trabalho e abre o Microsoft Edge já com a Integra pronta para usar.";
                btnPrincipal.Text = "Instalar e abrir a Integra";
            }
            btnRemover.Visible = instalado;
        }

        private void DefinirOcupado(bool valor)
        {
            ocupado = valor;
            Cursor = valor ? Cursors.AppStarting : Cursors.Default;
            btnPrincipal.Enabled = !valor;
            btnComoUsar.Enabled = !valor;
            btnRemover.Enabled = !valor;
            UseWaitCursor = valor;
        }

        private void IniciarFluxo()
        {
            if (ocupado) return;
            timerFechar.Stop();
            DefinirOcupado(true);
            lblStatus.ForeColor = Cores.Navy;
            lblStatus.Text = "Preparando a Integra...";
            lblDetalhe.Text = "Aguarde um momentinho. Na primeira vez, isso pode levar alguns segundos.";

            worker = new BackgroundWorker();
            worker.WorkerReportsProgress = true;
            worker.DoWork += delegate(object origem, DoWorkEventArgs args)
            {
                BackgroundWorker bg = (BackgroundWorker)origem;
                Fluxo fluxo = new Fluxo(delegate(string texto) { bg.ReportProgress(0, texto); });
                fluxo.PrepararEIniciar();
            };
            worker.ProgressChanged += delegate(object origem, ProgressChangedEventArgs args)
            {
                if (args.UserState != null) lblDetalhe.Text = args.UserState.ToString();
            };
            worker.RunWorkerCompleted += delegate(object origem, RunWorkerCompletedEventArgs args)
            {
                if (args.Error != null)
                {
                    DefinirOcupado(false);
                    string mensagem = Mensagens.Explicar(args.Error);
                    lblStatus.ForeColor = Cores.Vermelho;
                    lblStatus.Text = "Não foi possível abrir a Integra.";
                    lblDetalhe.Text = mensagem;
                    MessageBox.Show(this, mensagem, "Integra", MessageBoxButtons.OK, MessageBoxIcon.Warning);
                    return;
                }

                instalado = true;
                AtualizarTela();
                lblStatus.Text = "Pronto! A Integra abriu no Microsoft Edge.";
                lblDetalhe.Text = "Siga os passos da página que abriu no navegador. Da próxima vez, use o atalho Integra que ficou na área de trabalho.";
                DefinirOcupado(false);
                btnPrincipal.Enabled = false;
                btnComoUsar.Enabled = false;
                btnRemover.Enabled = false;
                timerFechar.Start();
            };
            worker.RunWorkerAsync();
        }

        private void Remover()
        {
            if (ocupado) return;
            DialogResult resposta = MessageBox.Show(
                this,
                "Remover a Integra deste computador?\r\n\r\nO atalho da área de trabalho e as configurações guardadas pela Integra serão apagados. O Microsoft Edge e os seus outros arquivos não são alterados.",
                "Remover a Integra",
                MessageBoxButtons.YesNo,
                MessageBoxIcon.Question,
                MessageBoxDefaultButton.Button2);
            if (resposta != DialogResult.Yes) return;
            try
            {
                Remocao.Remover();
                MessageBox.Show(this, "A Integra foi removida deste computador. O Microsoft Edge e os seus outros arquivos continuam iguais.", "Integra", MessageBoxButtons.OK, MessageBoxIcon.Information);
                instalado = false;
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
            Application.EnableVisualStyles();
            Application.SetCompatibleTextRenderingDefault(false);

            bool abrirDireto = false;
            if (args != null)
            {
                for (int i = 0; i < args.Length; i++)
                {
                    if (string.Equals(args[i], "--abrir", StringComparison.OrdinalIgnoreCase)) abrirDireto = true;
                }
            }

            if (abrirDireto)
            {
                try
                {
                    new Fluxo(null).PrepararEIniciar();
                    return 0;
                }
                catch (Exception ex)
                {
                    MessageBox.Show(Mensagens.Explicar(ex), "Integra", MessageBoxButtons.OK, MessageBoxIcon.Warning);
                    return 1;
                }
            }

            Application.Run(new FormPrincipal());
            return 0;
        }
    }
}
