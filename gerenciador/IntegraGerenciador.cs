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
[assembly: AssemblyDescription("Instala e abre a extensão Integra nos navegadores do Windows")]
[assembly: AssemblyCompany("Integra")]
[assembly: AssemblyProduct("Integra — Tecnologia que inclui.")]
[assembly: AssemblyVersion("1.1.1.0")]
[assembly: AssemblyFileVersion("1.1.1.0")]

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
        public const string VersaoGerenciador = "1.1.1";
        public const string VersaoExtensao = "2.1.0";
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
        public static string CaminhoExeInstalado { get { return Path.Combine(PastaLocal, "IntegraGerenciador.exe"); } }
        public static string CaminhoIcone { get { return Path.Combine(PastaLocal, "Integra.ico"); } }
        public static string CaminhoIconePng { get { return Path.Combine(PastaLocal, "icone.png"); } }
        public static string CaminhoBoasVindasLocal { get { return Path.Combine(PastaLocal, "boas-vindas.html"); } }
        public static string CaminhoSelo { get { return Path.Combine(PastaLocal, "versao.txt"); } }
        public static string CaminhoSelecao { get { return Path.Combine(PastaLocal, "selecao.txt"); } }

        /// <summary>
        /// Pasta do perfil separado de cada navegador. O Edge mantém o nome
        /// "Navegador" usado desde a versão 1.0.0 para não perder quem já instalou.
        /// </summary>
        public static string PastaNavegadorDe(string idNavegador)
        {
            if (string.Equals(idNavegador, "edge", StringComparison.OrdinalIgnoreCase))
            {
                return Path.Combine(PastaLocal, "Navegador");
            }
            return Path.Combine(PastaLocal, "Navegador-" + idNavegador);
        }

        public static string PastaNavegador { get { return PastaNavegadorDe("edge"); } }
        public static string CaminhoPreferenciasDe(string idNavegador) { return Path.Combine(Path.Combine(PastaNavegadorDe(idNavegador), "Default"), "Preferences"); }
        public static string CaminhoPreferenciasSegurasDe(string idNavegador) { return Path.Combine(Path.Combine(PastaNavegadorDe(idNavegador), "Default"), "Secure Preferences"); }
        public static string CaminhoBackupPreferenciasDe(string idNavegador) { return Path.Combine(Path.Combine(PastaNavegadorDe(idNavegador), "Default"), "Preferences.integra.bak"); }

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

        /// <summary>
        /// Atalho do menu Iniciar que abre a janela do gerenciador (sem --abrir),
        /// para instalar a Integra em outro navegador depois da primeira instalação.
        /// </summary>
        public static string CaminhoAtalhoOutroNavegador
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

    /// <summary>
    /// Navegador encontrado no computador e a forma de instalar a Integra nele.
    /// </summary>
    internal sealed class NavegadorInfo
    {
        public string Id;
        public string Nome;
        public string CaminhoExe;
        public string UrlExtensoes;
        public string UrlDownload;
        public string ModoTexto;
        public string NomeCaixa;
        public bool Automatico;
        public bool Validado;

        public bool Guiado { get { return !Automatico; } }

        public override string ToString()
        {
            return Nome + " — " + ModoTexto;
        }
    }

    internal static class Navegadores
    {
        // A ordem também é a ordem de preferência para o atalho Integra.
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
                n.NomeCaixa = "Microsoft Edge";
                n.Automatico = true;
                n.Validado = true;
                n.ModoTexto = "instalação automática (recomendado)";
                n.UrlExtensoes = "edge://extensions/";
                n.UrlDownload = "https://www.microsoft.com/edge";
            }
            else if (n.Id == "chrome")
            {
                n.Nome = "Google Chrome";
                n.NomeCaixa = "Google Chrome";
                n.Automatico = false;
                n.ModoTexto = "passo a passo manual";
                n.UrlExtensoes = "chrome://extensions/";
                n.UrlDownload = "https://www.google.com/chrome/";
            }
            else if (n.Id == "brave")
            {
                n.Nome = "Brave";
                n.NomeCaixa = "Brave";
                n.Automatico = true;
                n.Validado = false;
                n.ModoTexto = "instalação automática (em teste)";
                n.UrlExtensoes = "brave://extensions/";
                n.UrlDownload = "https://brave.com/download/";
            }
            else if (n.Id == "opera")
            {
                n.Nome = "Opera";
                n.NomeCaixa = "Opera";
                n.Automatico = true;
                n.Validado = false;
                n.ModoTexto = "instalação automática (em teste)";
                n.UrlExtensoes = "opera://extensions/";
                n.UrlDownload = "https://www.opera.com/download";
            }
            else
            {
                n.Nome = "Mozilla Firefox";
                n.NomeCaixa = "Mozilla Firefox";
                n.Automatico = false;
                n.ModoTexto = "passo a passo manual";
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

        public static NavegadorInfo PorId(List<NavegadorInfo> navegadores, string id)
        {
            if (navegadores == null) return null;
            for (int i = 0; i < navegadores.Count; i++)
            {
                if (string.Equals(navegadores[i].Id, id, StringComparison.OrdinalIgnoreCase)) return navegadores[i];
            }
            return null;
        }
    }

    /// <summary>
    /// O que o fluxo preparou: navegadores automáticos prontos para abrir e
    /// navegadores que precisam do passo a passo manual.
    /// </summary>
    internal sealed class ResultadoFluxo
    {
        public List<NavegadorInfo> ParaAbrir = new List<NavegadorInfo>();
        public List<NavegadorInfo> Guias = new List<NavegadorInfo>();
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

        public static List<string> LerSelecao()
        {
            List<string> ids = new List<string>();
            try
            {
                if (!File.Exists(Config.CaminhoSelecao)) return ids;
                string[] linhas = File.ReadAllLines(Config.CaminhoSelecao, Encoding.UTF8);
                for (int i = 0; i < linhas.Length; i++)
                {
                    string id = linhas[i].Trim().ToLowerInvariant();
                    if (id.Length == 0 || !Navegadores.IdConhecido(id)) continue;
                    if (!ids.Contains(id)) ids.Add(id);
                }
            }
            catch { }
            return ids;
        }

        public static void SalvarSelecao(List<NavegadorInfo> selecionados)
        {
            try
            {
                Directory.CreateDirectory(Config.PastaLocal);
                List<string> ids = new List<string>();
                if (selecionados != null)
                {
                    for (int i = 0; i < selecionados.Count; i++) ids.Add(selecionados[i].Id);
                }
                File.WriteAllLines(Config.CaminhoSelecao, ids.ToArray(), new UTF8Encoding(false));
            }
            catch { }
        }

        public static bool NaoAbrirExterno()
        {
            string valor = Environment.GetEnvironmentVariable("INTEGRA_GERENCIADOR_NAO_ABRIR");
            return valor == "1" || string.Equals(valor, "true", StringComparison.OrdinalIgnoreCase);
        }

        /// <summary>Seleção padrão quando ainda não há nada salvo: Edge; se não houver, o primeiro encontrado.</summary>
        public static List<NavegadorInfo> SelecaoPadrao(List<NavegadorInfo> detectados)
        {
            List<NavegadorInfo> escolhidos = new List<NavegadorInfo>();
            if (detectados == null || detectados.Count == 0) return escolhidos;
            NavegadorInfo edge = Navegadores.PorId(detectados, "edge");
            if (edge != null) { escolhidos.Add(edge); return escolhidos; }
            for (int i = 0; i < detectados.Count; i++)
            {
                if (detectados[i].Automatico) { escolhidos.Add(detectados[i]); return escolhidos; }
            }
            escolhidos.Add(detectados[0]);
            return escolhidos;
        }

        /// <summary>
        /// Prepara arquivos, atalhos e perfis dos navegadores escolhidos. Não abre
        /// janelas: devolve o que deve ser aberto e o que precisa de passo a passo.
        /// </summary>
        public ResultadoFluxo Preparar(List<NavegadorInfo> selecionados, List<string> anteriores)
        {
            if (selecionados == null || selecionados.Count == 0)
            {
                throw new ErroAmigavel("Marque pelo menos um navegador na lista.");
            }
            if (anteriores == null) anteriores = new List<string>();

            Avisar("Copiando os arquivos da Integra...");
            Directory.CreateDirectory(Config.PastaLocal);
            PrepararArquivos();

            Avisar("Criando o atalho Integra...");
            CriarAtalhos();

            ResultadoFluxo resultado = new ResultadoFluxo();
            List<NavegadorInfo> automaticos = new List<NavegadorInfo>();
            List<NavegadorInfo> guiados = new List<NavegadorInfo>();
            for (int i = 0; i < selecionados.Count; i++)
            {
                NavegadorInfo nav = selecionados[i];
                if (nav == null) continue;
                if (nav.Automatico)
                {
                    Avisar("Preparando o " + nav.Nome + "...");
                    bool pronto = PrepararNavegador(nav);
                    if (pronto) automaticos.Add(nav);
                    else
                    {
                        // Brave e Opera usam o mesmo esquema do Edge, mas não foram
                        // validados em execução. Se o registro não aparecer, cai no
                        // passo a passo em vez de fingir que deu certo.
                        guiados.Add(nav);
                        resultado.Guias.Add(nav);
                    }
                }
                else
                {
                    guiados.Add(nav);
                    if (!anteriores.Contains(nav.Id)) resultado.Guias.Add(nav);
                }
            }

            SalvarSelecao(selecionados);

            // Navegadores automáticos marcados agora pela primeira vez abrem em seguida.
            for (int i = 0; i < automaticos.Count; i++)
            {
                if (!anteriores.Contains(automaticos[i].Id)) resultado.ParaAbrir.Add(automaticos[i]);
            }

            // Nada novo para instalar: é só abrir. O navegador automático principal
            // é reaberto no perfil da Integra. Sem automático, os manuais já
            // instalados abrem no navegador normal (o Firefox precisa do passo a
            // passo para recarregar o complemento temporário).
            // Quando há um navegador novo para instalar, o navegador antigo não é
            // reaberto por cima do passo a passo novo.
            if (resultado.ParaAbrir.Count == 0 && resultado.Guias.Count == 0)
            {
                if (automaticos.Count > 0)
                {
                    resultado.ParaAbrir.Add(automaticos[0]);
                }
                else
                {
                    NavegadorInfo manualDireto = null;
                    for (int i = 0; i < guiados.Count; i++)
                    {
                        if (guiados[i].Id != "firefox") { manualDireto = guiados[i]; break; }
                    }
                    if (manualDireto != null) resultado.ParaAbrir.Add(manualDireto);
                    else if (guiados.Count > 0) resultado.Guias.Add(guiados[0]);
                }
            }
            return resultado;
        }

        /// <summary>
        /// Fluxo do atalho Integra (--abrir): usa a última seleção salva, ou o Edge
        /// quando ainda não existe seleção (quem vem da versão 1.0.0).
        /// </summary>
        public ResultadoFluxo PrepararPeloAtalho()
        {
            List<NavegadorInfo> detectados = Navegadores.Detectar();
            if (detectados.Count == 0)
            {
                throw new ErroAmigavel("Não encontrei Edge, Chrome, Brave, Opera nem Firefox neste computador. Abra o gerenciador Integra para ver as opções.");
            }
            List<string> salvas = LerSelecao();
            List<NavegadorInfo> selecionados = new List<NavegadorInfo>();
            for (int i = 0; i < detectados.Count; i++)
            {
                if (salvas.Contains(detectados[i].Id)) selecionados.Add(detectados[i]);
            }
            if (selecionados.Count == 0)
            {
                return PrepararPrimeiraVez(SelecaoPadrao(detectados));
            }
            // Só reabre: a seleção já é conhecida, então não reaparece passo a passo
            // de navegador manual já instalado. Automáticos abrem no perfil da Integra;
            // manuais abrem no navegador normal; Firefox mostra o passo a passo.
            return Preparar(selecionados, salvas);
        }

        private ResultadoFluxo PrepararPrimeiraVez(List<NavegadorInfo> selecionados)
        {
            ResultadoFluxo resultado = Preparar(selecionados, new List<string>());
            // Numa instalação nova (ou vinda da 1.0.0), o atalho só abre sozinho
            // navegadores automáticos. Se só houver manual, mostra o passo a passo.
            if (resultado.ParaAbrir.Count > 0)
            {
                resultado.Guias.Clear();
            }
            else if (resultado.Guias.Count > 1)
            {
                resultado.Guias.RemoveRange(1, resultado.Guias.Count - 1);
            }
            return resultado;
        }

        public void AbrirNavegadores(List<NavegadorInfo> lista)
        {
            if (lista == null) return;
            for (int i = 0; i < lista.Count; i++) AbrirNavegador(lista[i]);
        }

        public static void AbrirPaginaExtensoes(NavegadorInfo nav)
        {
            if (nav == null) return;
            if (NaoAbrirExterno()) return;
            try
            {
                string args;
                if (nav.Id == "firefox")
                {
                    args = "-new-window " + Recursos.Aspas(nav.UrlExtensoes);
                }
                else
                {
                    args = "--new-window " + Recursos.Aspas(nav.UrlExtensoes);
                }
                ProcessStartInfo psi = new ProcessStartInfo(nav.CaminhoExe, args);
                psi.UseShellExecute = true;
                Process.Start(psi);
            }
            catch
            {
                // O texto do passo a passo também ensina a digitar o endereço à mão.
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

        public static void AbrirSite(string url)
        {
            if (string.IsNullOrEmpty(url) || NaoAbrirExterno()) return;
            try
            {
                ProcessStartInfo psi = new ProcessStartInfo(url);
                psi.UseShellExecute = true;
                Process.Start(psi);
            }
            catch { }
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
            try
            {
                // Sem argumentos: abre a janela do gerenciador para marcar outro navegador.
                CriarAtalho(Config.CaminhoAtalhoOutroNavegador, exe, "", Config.PastaLocal, Config.CaminhoIcone, "Instalar a Integra em outro navegador");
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

        private bool PrepararNavegador(NavegadorInfo nav)
        {
            if (nav == null || string.IsNullOrEmpty(nav.CaminhoExe) || !File.Exists(nav.CaminhoExe)) return false;
            string pasta = Config.PastaNavegadorDe(nav.Id);
            Directory.CreateDirectory(pasta);
            string id = Recursos.CalcularIdExtensao(Config.PastaExtensao);
            bool registrada = ArquivoContem(Config.CaminhoPreferenciasSegurasDe(nav.Id), id);
            if (!registrada)
            {
                InicializarPerfil(nav, pasta);
                registrada = ArquivoContem(Config.CaminhoPreferenciasSegurasDe(nav.Id), id);
            }
            if (!registrada) return false;
            Fixar(nav.Id, id);
            AjustarNomeNoLocalState(pasta);
            return true;
        }

        private static void AjustarNomeNoLocalState(string pasta)
        {
            string caminho = Path.Combine(pasta, "Local State");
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

        private void InicializarPerfil(NavegadorInfo nav, string pasta)
        {
            Avisar("Preparando o " + nav.Nome + ". Na primeira vez, isso leva alguns segundos...");
            string id = Recursos.CalcularIdExtensao(Config.PastaExtensao);
            string args = "--headless=new --disable-gpu --no-first-run --no-default-browser-check --disable-sync --dump-dom "
                + "--user-data-dir=" + Recursos.Aspas(pasta)
                + " --load-extension=" + Recursos.Aspas(Config.PastaExtensao)
                + " about:blank";

            for (int tentativa = 0; tentativa < 2; tentativa++)
            {
                try
                {
                    ProcessStartInfo psi = new ProcessStartInfo(nav.CaminhoExe, args);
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
                if (ArquivoContem(Config.CaminhoPreferenciasSegurasDe(nav.Id), id)) break;
            }
        }

        private static void Fixar(string idNavegador, string id)
        {
            string pref = Config.CaminhoPreferenciasDe(idNavegador);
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
                if (existia && !File.Exists(Config.CaminhoBackupPreferenciasDe(idNavegador)))
                {
                    File.Copy(pref, Config.CaminhoBackupPreferenciasDe(idNavegador), false);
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

        private void AbrirNavegador(NavegadorInfo nav)
        {
            if (nav == null) return;
            if (NaoAbrirExterno()) return;
            if (!nav.Automatico)
            {
                // Navegador com instalação manual (Chrome, Firefox ou Brave/Opera com
                // passo a passo): a extensão fica no perfil normal da pessoa, então
                // basta abrir o navegador. O Firefox nunca chega aqui: ele precisa do
                // passo a passo para recarregar o complemento temporário.
                try
                {
                    ProcessStartInfo normal = new ProcessStartInfo(nav.CaminhoExe);
                    normal.UseShellExecute = true;
                    Process processo = Process.Start(normal);
                    if (processo == null)
                    {
                        throw new ErroAmigavel("Não consegui abrir o " + nav.Nome + ". Abra pelo atalho normal do navegador.");
                    }
                }
                catch (ErroAmigavel)
                {
                    throw;
                }
                catch (Exception ex)
                {
                    throw new ErroAmigavel("Não consegui abrir o " + nav.Nome + ". Abra pelo atalho normal do navegador. (" + ex.Message + ")");
                }
                return;
            }
            string pasta = Config.PastaNavegadorDe(nav.Id);
            Directory.CreateDirectory(pasta);
            string args = "--user-data-dir=" + Recursos.Aspas(pasta)
                + " --load-extension=" + Recursos.Aspas(Config.PastaExtensao)
                + " --no-first-run --no-default-browser-check --disable-sync --new-window "
                + Recursos.Aspas(Config.UrlBoasVindas);
            try
            {
                ProcessStartInfo psi = new ProcessStartInfo(nav.CaminhoExe, args);
                psi.UseShellExecute = true;
                psi.WindowStyle = ProcessWindowStyle.Maximized;
                psi.WorkingDirectory = Config.PastaLocal;
                Process processo = Process.Start(psi);
                if (processo == null)
                {
                    throw new ErroAmigavel("Não consegui abrir o " + nav.Nome + ". Tente pelo atalho Integra da área de trabalho.");
                }
            }
            catch (ErroAmigavel)
            {
                throw;
            }
            catch (Exception ex)
            {
                throw new ErroAmigavel("Não consegui abrir o " + nav.Nome + ". Tente pelo atalho Integra da área de trabalho. (" + ex.Message + ")");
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
                // Perfis separados da Integra (Edge, Brave, Opera e qualquer outro que venha a existir).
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

                ApagarArquivo(Config.CaminhoAtalhoDesktop);
                ApagarArquivo(Config.CaminhoAtalhoMenuIniciar);
                ApagarArquivo(Config.CaminhoAtalhoOutroNavegador);
                ApagarArquivo(Config.CaminhoIcone);
                ApagarArquivo(Config.CaminhoIconePng);
                ApagarArquivo(Config.CaminhoBoasVindasLocal);
                ApagarArquivo(Config.CaminhoSelo);
                ApagarArquivo(Config.CaminhoSelecao);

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
            ClientSize = new Size(900, 655);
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
                "1. Abra o navegador pelo atalho Integra\r\n" +
                "Na área de trabalho, dê dois cliques no ícone azul com a letra I amarela. O navegador escolhido abre já com a Integra pronta.\r\n\r\n" +
                "2. Clique no botão da Integra\r\n" +
                "No canto de cima do navegador, procure o quadradinho azul com a letra I amarela e clique nele. Se ele não aparecer, clique no ícone de peça de quebra-cabeça (Extensões), procure “Integra — Tecnologia que inclui.” e clique no alfinete.\r\n\r\n" +
                "3. Entre na sua conta\r\n" +
                "Digite seu e-mail e sua senha e clique em Entrar. Se ainda não tem conta, clique em Criar conta e siga as instruções; o primeiro acesso pede para confirmar o e-mail. Se esquecer a senha, clique em “Esqueci minha senha”.\r\n\r\n" +
                "4. Use os botões da Integra\r\n" +
                "Com a conta aberta, use Tamanho da página, Alto contraste, Ler em voz alta, Cursor, Modo de leitura e Restaurar configurações. As mudanças valem para a página que está aberta na aba.\r\n\r\n" +
                "Se você usa Chrome, Brave, Opera ou Firefox\r\n" +
                "No Chrome e no Firefox a instalação é manual: ao marcar um deles no gerenciador, aparece um passo a passo na tela. No Brave e no Opera, o gerenciador tenta instalar sozinho; se não conseguir, também mostra o passo a passo. No Firefox, o passo a passo precisa ser repetido quando o navegador é fechado.\r\n\r\n" +
                "Para usar em outro navegador\r\n" +
                "Abra o menu Iniciar do Windows, procure “Integra - instalar em outro navegador” e marque o navegador que você também usa. O atalho Integra da área de trabalho só abre o navegador que já está pronto.\r\n\r\n" +
                "Para usar em outro site\r\n" +
                "Abra o site normalmente neste mesmo navegador e clique de novo no botão da Integra. Para abrir o navegador da Integra outra vez, use sempre o atalho Integra da área de trabalho.";
            Destacar(texto, "1. Abra o navegador pelo atalho Integra");
            Destacar(texto, "2. Clique no botão da Integra");
            Destacar(texto, "3. Entre na sua conta");
            Destacar(texto, "4. Use os botões da Integra");
            Destacar(texto, "Se você usa Chrome, Brave, Opera ou Firefox");
            Destacar(texto, "Para usar em outro navegador");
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
        private readonly NavegadorInfo navegador;
        private readonly bool automaticoFalhou;

        public FormGuia(NavegadorInfo nav, bool falhouAutomatico)
        {
            navegador = nav;
            automaticoFalhou = falhouAutomatico;
            Text = "Passo a passo no " + nav.Nome;
            StartPosition = FormStartPosition.CenterParent;
            ClientSize = new Size(920, 700);
            MinimumSize = new Size(820, 620);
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
            texto.Text = MontarTexto(nav, falhouAutomatico);
            DestacarTitulos(texto);
            texto.Select(0, 0);

            FlowLayoutPanel rodape = new FlowLayoutPanel();
            rodape.Dock = DockStyle.Fill;
            rodape.FlowDirection = FlowDirection.RightToLeft;
            rodape.WrapContents = true;
            rodape.AutoSize = true;
            rodape.BackColor = Cores.Fundo;
            rodape.Padding = new Padding(24, 6, 24, 16);

            Button fechar = new Button();
            fechar.Text = "Fechar";
            fechar.Size = new Size(130, 54);
            fechar.Margin = new Padding(10, 0, 0, 0);
            fechar.FlatStyle = FlatStyle.Flat;
            fechar.FlatAppearance.BorderSize = 0;
            fechar.FlatAppearance.MouseOverBackColor = Cores.Verde;
            fechar.BackColor = Cores.Navy;
            fechar.ForeColor = Color.White;
            fechar.Font = new Font("Segoe UI", 15F, FontStyle.Bold, GraphicsUnit.Point);
            fechar.Cursor = Cursors.Hand;
            fechar.UseVisualStyleBackColor = false;
            fechar.DialogResult = DialogResult.OK;
            rodape.Controls.Add(fechar);

            Button pasta = new Button();
            pasta.Text = "Abrir a pasta da extensão";
            pasta.Size = new Size(285, 54);
            pasta.Margin = new Padding(10, 0, 0, 0);
            pasta.FlatStyle = FlatStyle.Flat;
            pasta.FlatAppearance.BorderSize = 2;
            pasta.FlatAppearance.BorderColor = Cores.Navy;
            pasta.BackColor = Cores.Fundo;
            pasta.ForeColor = Cores.Navy;
            pasta.Font = new Font("Segoe UI", 14.5F, FontStyle.Bold, GraphicsUnit.Point);
            pasta.Cursor = Cursors.Hand;
            pasta.UseVisualStyleBackColor = false;
            pasta.Click += delegate { Fluxo.AbrirPastaExtensao(); };
            rodape.Controls.Add(pasta);

            Button abrir = new Button();
            abrir.Text = "Abrir o " + nav.Nome;
            abrir.Size = new Size(300, 54);
            abrir.Margin = new Padding(10, 0, 0, 0);
            abrir.FlatStyle = FlatStyle.Flat;
            abrir.FlatAppearance.BorderSize = 0;
            abrir.FlatAppearance.MouseOverBackColor = Cores.Verde;
            abrir.BackColor = Cores.Navy;
            abrir.ForeColor = Color.White;
            abrir.Font = new Font("Segoe UI", 15F, FontStyle.Bold, GraphicsUnit.Point);
            abrir.Cursor = Cursors.Hand;
            abrir.UseVisualStyleBackColor = false;
            abrir.Click += delegate { Fluxo.AbrirPaginaExtensoes(navegador); };
            rodape.Controls.Add(abrir);

            raiz.Controls.Add(topo, 0, 0);
            raiz.Controls.Add(texto, 0, 1);
            raiz.Controls.Add(rodape, 0, 2);
            Controls.Add(raiz);

            AcceptButton = fechar;
            CancelButton = fechar;
        }

        private static string MontarTexto(NavegadorInfo nav, bool falhouAutomatico)
        {
            StringBuilder sb = new StringBuilder();
            if (nav.Automatico)
            {
                sb.Append("A instalação automática no " + nav.Nome + " não funcionou nesta versão.\r\n");
                sb.Append("Por isso, siga estes passos manuais uma vez. Eles valem só para este navegador.\r\n\r\n");
            }
            else
            {
                sb.Append("O " + nav.Nome + " não aceita que a Integra seja instalada sozinha.\r\n");
                sb.Append("Por isso, estes passos são feitos à mão uma vez só.\r\n\r\n");
            }

            sb.Append("1. Abra o " + nav.Nome + " nas extensões\r\n");
            sb.Append("Clique no botão azul abaixo. Se a página não abrir, digite " + nav.UrlExtensoes + " na barra de endereços e aperte Enter.\r\n\r\n");

            if (nav.Id == "firefox")
            {
                sb.Append("2. Clique em Carregar complemento temporário\r\n");
                sb.Append("Na página que abrir, procure “Este Firefox” e clique em “Carregar complemento temporário...”.\r\n\r\n");
                sb.Append("3. Escolha o arquivo manifest.json\r\n");
                sb.Append("Na janela que abrir, entre na pasta Extensao e escolha o arquivo manifest.json. O botão “Abrir a pasta da extensão” abaixo mostra onde ela fica (%LOCALAPPDATA%\\Integra\\Extensao).\r\n\r\n");
                sb.Append("4. Confira se a Integra apareceu\r\n");
                sb.Append("A Integra aparece na lista de complementos temporários. Clique no ícone de peça de quebra-cabeça no alto do Firefox para ver o botão dela.\r\n\r\n");
                sb.Append("Importante\r\n");
                sb.Append("O Firefox apaga complementos temporários quando é fechado. Ao abrir o Firefox de novo, repita estes passos ou abra o gerenciador Integra.\r\n");
            }
            else
            {
                sb.Append("2. Ligue o Modo do desenvolvedor\r\n");
                sb.Append("No canto de cima à direita da página, clique em “Modo do desenvolvedor” para o botão ficar azul.\r\n\r\n");
                sb.Append("3. Clique em “Carregar sem compactação”\r\n");
                sb.Append("Também pode aparecer como “Carregar descompactada”. Na janela que abrir, escolha a pasta Extensao. O botão “Abrir a pasta da extensão” abaixo mostra onde ela fica (%LOCALAPPDATA%\\Integra\\Extensao).\r\n\r\n");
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
        private readonly Button btnPrincipal;
        private readonly Button btnComoUsar;
        private readonly Label lblInfo;
        private readonly Button btnRemover;
        private readonly Button btnMarcarTodos;
        private readonly Button btnDesmarcarTodos;
        private readonly Panel painelLista;
        private readonly List<NavegadorInfo> navegadores;
        private readonly Dictionary<string, CheckBox> caixas;
        private readonly List<string> selecaoAnterior;
        private Label lblVazio;
        private LinkLabel linkBaixar;
        private readonly Timer timerFechar;
        private BackgroundWorker worker;
        private bool ocupado;
        private bool instalado;

        public FormPrincipal()
        {
            selecaoAnterior = Fluxo.LerSelecao();
            navegadores = Navegadores.Detectar();
            caixas = new Dictionary<string, CheckBox>(StringComparer.OrdinalIgnoreCase);
            instalado = Fluxo.EstaInstalado();

            Text = "Integra — Gerenciador";
            StartPosition = FormStartPosition.CenterScreen;
            ClientSize = new Size(920, 680);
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
            painel.Padding = new Padding(36, 18, 36, 12);
            painel.ColumnCount = 1;
            painel.RowCount = 8;
            painel.ColumnStyles.Add(new ColumnStyle(SizeType.Percent, 100F));
            painel.RowStyles.Add(new RowStyle(SizeType.AutoSize));
            painel.RowStyles.Add(new RowStyle(SizeType.AutoSize));
            painel.RowStyles.Add(new RowStyle(SizeType.AutoSize));
            painel.RowStyles.Add(new RowStyle(SizeType.Percent, 100F));
            painel.RowStyles.Add(new RowStyle(SizeType.AutoSize));
            painel.RowStyles.Add(new RowStyle(SizeType.Absolute, 78F));
            painel.RowStyles.Add(new RowStyle(SizeType.Absolute, 58F));
            painel.RowStyles.Add(new RowStyle(SizeType.AutoSize));

            lblStatus = new Label();
            lblStatus.AutoSize = true;
            lblStatus.Dock = DockStyle.Fill;
            lblStatus.Font = new Font("Segoe UI", 21F, FontStyle.Bold, GraphicsUnit.Point);
            lblStatus.ForeColor = Cores.Navy;
            lblStatus.Margin = new Padding(0, 0, 0, 4);
            painel.Controls.Add(lblStatus, 0, 0);

            lblDetalhe = new Label();
            lblDetalhe.AutoSize = true;
            lblDetalhe.Dock = DockStyle.Fill;
            lblDetalhe.Font = new Font("Segoe UI", 14.5F, FontStyle.Regular, GraphicsUnit.Point);
            lblDetalhe.ForeColor = Cores.Navy;
            lblDetalhe.Margin = new Padding(0, 0, 0, 8);
            painel.Controls.Add(lblDetalhe, 0, 1);

            Label lblListaTitulo = new Label();
            lblListaTitulo.Text = "Navegadores encontrados neste computador";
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
            painelLista.Margin = new Padding(0, 0, 0, 4);
            painelLista.Resize += delegate { AjustarLista(); };
            painel.Controls.Add(painelLista, 0, 3);

            FlowLayoutPanel faixaMarcar = new FlowLayoutPanel();
            faixaMarcar.Dock = DockStyle.Fill;
            faixaMarcar.AutoSize = true;
            faixaMarcar.WrapContents = false;
            faixaMarcar.BackColor = Cores.Fundo;
            faixaMarcar.Margin = new Padding(0, 0, 0, 2);
            faixaMarcar.Padding = new Padding(0, 4, 0, 2);

            btnMarcarTodos = CriarBotaoLista("Marcar todos", 176);
            btnMarcarTodos.Click += delegate { if (!ocupado) MarcarTodos(true); };
            faixaMarcar.Controls.Add(btnMarcarTodos);

            btnDesmarcarTodos = CriarBotaoLista("Desmarcar todos", 196);
            btnDesmarcarTodos.Click += delegate { if (!ocupado) MarcarTodos(false); };
            faixaMarcar.Controls.Add(btnDesmarcarTodos);
            painel.Controls.Add(faixaMarcar, 0, 4);

            btnPrincipal = new Button();
            btnPrincipal.Dock = DockStyle.Fill;
            btnPrincipal.Margin = new Padding(0, 6, 0, 6);
            btnPrincipal.Font = new Font("Segoe UI", 20.5F, FontStyle.Bold, GraphicsUnit.Point);
            btnPrincipal.FlatStyle = FlatStyle.Flat;
            btnPrincipal.FlatAppearance.BorderSize = 0;
            btnPrincipal.FlatAppearance.MouseOverBackColor = Cores.Verde;
            btnPrincipal.FlatAppearance.MouseDownBackColor = Cores.NavyEscuro;
            btnPrincipal.BackColor = Cores.Navy;
            btnPrincipal.ForeColor = Color.White;
            btnPrincipal.Cursor = Cursors.Hand;
            btnPrincipal.UseVisualStyleBackColor = false;
            btnPrincipal.Click += delegate { IniciarFluxo(); };
            painel.Controls.Add(btnPrincipal, 0, 5);

            btnComoUsar = new Button();
            btnComoUsar.Dock = DockStyle.Fill;
            btnComoUsar.Margin = new Padding(0, 0, 0, 8);
            btnComoUsar.Text = "Como usar a Integra";
            btnComoUsar.Font = new Font("Segoe UI", 15.5F, FontStyle.Bold, GraphicsUnit.Point);
            btnComoUsar.FlatStyle = FlatStyle.Flat;
            btnComoUsar.FlatAppearance.BorderSize = 2;
            btnComoUsar.FlatAppearance.BorderColor = Cores.Navy;
            btnComoUsar.BackColor = Cores.Fundo;
            btnComoUsar.ForeColor = Cores.Navy;
            btnComoUsar.Cursor = Cursors.Hand;
            btnComoUsar.UseVisualStyleBackColor = false;
            btnComoUsar.MouseEnter += delegate
            {
                if (!ocupado && btnComoUsar.Enabled)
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
            painel.Controls.Add(btnComoUsar, 0, 6);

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
            lblInfo.Text = "Funciona com Edge, Chrome, Brave, Opera e Firefox. Os dados da Integra ficam guardados só neste computador.";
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
            painel.Controls.Add(rodape, 0, 7);

            raiz.Controls.Add(banner, 0, 0);
            raiz.Controls.Add(painel, 0, 1);
            Controls.Add(raiz);

            MontarListaNavegadores();

            timerFechar = new Timer();
            timerFechar.Interval = 2600;
            timerFechar.Tick += delegate
            {
                timerFechar.Stop();
                Close();
            };

            AtualizarTela();
        }

        private static Button CriarBotaoLista(string texto, int largura)
        {
            Button botao = new Button();
            botao.Text = texto;
            botao.Size = new Size(largura, 44);
            botao.Margin = new Padding(0, 0, 12, 0);
            botao.FlatStyle = FlatStyle.Flat;
            botao.FlatAppearance.BorderSize = 2;
            botao.FlatAppearance.BorderColor = Cores.Navy;
            botao.FlatAppearance.MouseOverBackColor = Cores.Verde;
            botao.BackColor = Color.White;
            botao.ForeColor = Cores.Navy;
            botao.Font = new Font("Segoe UI", 13.5F, FontStyle.Bold, GraphicsUnit.Point);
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
                botao.BackColor = Color.White;
                botao.ForeColor = Cores.Navy;
            };
            return botao;
        }

        private void MontarListaNavegadores()
        {
            painelLista.Controls.Clear();
            caixas.Clear();

            if (navegadores.Count == 0)
            {
                lblVazio = new Label();
                lblVazio.Text = "Não encontrei Edge, Chrome, Brave, Opera nem Firefox neste computador. Instale um navegador e abra o gerenciador de novo.";
                lblVazio.Font = new Font("Segoe UI", 14.5F, FontStyle.Regular, GraphicsUnit.Point);
                lblVazio.ForeColor = Cores.Navy;
                lblVazio.AutoSize = false;
                lblVazio.BackColor = Color.Transparent;
                painelLista.Controls.Add(lblVazio);

                linkBaixar = new LinkLabel();
                linkBaixar.Text = "Baixar o Microsoft Edge";
                linkBaixar.Font = new Font("Segoe UI", 14F, FontStyle.Regular, GraphicsUnit.Point);
                linkBaixar.AutoSize = true;
                linkBaixar.LinkColor = Cores.Verde;
                linkBaixar.ActiveLinkColor = Cores.Navy;
                linkBaixar.LinkClicked += delegate { Fluxo.AbrirSite("https://www.microsoft.com/edge"); };
                painelLista.Controls.Add(linkBaixar);

                AjustarLista();
                return;
            }

            bool temSelecaoSalva = false;
            for (int i = 0; i < navegadores.Count; i++)
            {
                NavegadorInfo nav = navegadores[i];
                CheckBox caixa = new CheckBox();
                caixa.Text = nav.Nome + " — " + nav.ModoTexto;
                caixa.Tag = nav;
                caixa.AutoSize = false;
                caixa.Height = 44;
                caixa.Font = new Font("Segoe UI", 14.5F, FontStyle.Regular, GraphicsUnit.Point);
                caixa.ForeColor = Cores.Navy;
                caixa.BackColor = Color.White;
                caixa.CheckAlign = ContentAlignment.MiddleLeft;
                caixa.TextAlign = ContentAlignment.MiddleLeft;
                caixa.Padding = new Padding(8, 0, 6, 0);
                caixa.FlatStyle = FlatStyle.Standard;
                caixa.Cursor = Cursors.Hand;
                caixa.Checked = selecaoAnterior.Contains(nav.Id);
                caixa.CheckedChanged += delegate { AtualizarTextoBotaoPrincipal(); };
                if (caixa.Checked) temSelecaoSalva = true;
                caixa.MouseEnter += delegate(object origem, EventArgs e)
                {
                    CheckBox atual = origem as CheckBox;
                    if (atual != null && atual.Enabled) atual.BackColor = Cores.CremeClaro;
                };
                caixa.MouseLeave += delegate(object origem, EventArgs e)
                {
                    CheckBox atual = origem as CheckBox;
                    if (atual != null) atual.BackColor = Color.White;
                };
                caixas[nav.Id] = caixa;
                painelLista.Controls.Add(caixa);
            }

            if (!temSelecaoSalva)
            {
                List<NavegadorInfo> padrao = Fluxo.SelecaoPadrao(navegadores);
                for (int i = 0; i < padrao.Count; i++)
                {
                    CheckBox caixa;
                    if (caixas.TryGetValue(padrao[i].Id, out caixa)) caixa.Checked = true;
                }
            }
            AjustarLista();
        }

        private void AjustarLista()
        {
            int largura = painelLista.ClientSize.Width;
            if (lblVazio != null)
            {
                lblVazio.Location = new Point(14, 12);
                lblVazio.Size = new Size(Math.Max(120, largura - 34), 84);
                if (linkBaixar != null) linkBaixar.Location = new Point(14, 102);
                return;
            }
            int y = 6;
            for (int i = 0; i < navegadores.Count; i++)
            {
                CheckBox caixa;
                if (!caixas.TryGetValue(navegadores[i].Id, out caixa)) continue;
                caixa.Location = new Point(6, y);
                caixa.Size = new Size(Math.Max(200, largura - 16), 44);
                y += 45;
            }
        }

        private void MarcarTodos(bool marcado)
        {
            foreach (CheckBox caixa in caixas.Values) caixa.Checked = marcado;
        }

        private List<NavegadorInfo> Selecionados()
        {
            List<NavegadorInfo> selecionados = new List<NavegadorInfo>();
            for (int i = 0; i < navegadores.Count; i++)
            {
                CheckBox caixa;
                if (caixas.TryGetValue(navegadores[i].Id, out caixa) && caixa.Checked) selecionados.Add(navegadores[i]);
            }
            return selecionados;
        }

        private void AtualizarTela()
        {
            instalado = Fluxo.EstaInstalado();
            lblStatus.ForeColor = Cores.Navy;
            if (navegadores.Count == 0)
            {
                lblStatus.Text = "Nenhum navegador compatível foi encontrado.";
                lblDetalhe.Text = "Instale o Microsoft Edge, o Google Chrome, o Brave, o Opera ou o Firefox e abra este gerenciador de novo.";
                btnPrincipal.Text = "Instalar e abrir a Integra";
                btnRemover.Visible = instalado;
                EstilizarBotoesPrincipais(!ocupado);
                return;
            }
            EstilizarBotoesPrincipais(!ocupado);
            if (instalado)
            {
                lblStatus.Text = "A Integra já está instalada neste computador.";
                lblDetalhe.Text = "Para usar em outro navegador, marque-o na lista abaixo e clique no botão. Para só abrir a Integra, deixe os navegadores como estão e clique em Abrir a Integra.";
            }
            else
            {
                lblStatus.Text = "A Integra ainda não está instalada neste computador.";
                lblDetalhe.Text = "Marque abaixo em quais navegadores você quer usar a Integra e clique no botão. O Edge instala sozinho; Chrome e Firefox mostram um passo a passo.";
            }
            btnRemover.Visible = instalado;
            AtualizarTextoBotaoPrincipal();
        }

        private bool HaNavegadorNovo()
        {
            for (int i = 0; i < navegadores.Count; i++)
            {
                CheckBox caixa;
                if (caixas.TryGetValue(navegadores[i].Id, out caixa) && caixa.Checked
                    && !selecaoAnterior.Contains(navegadores[i].Id))
                {
                    return true;
                }
            }
            return false;
        }

        private void AtualizarTextoBotaoPrincipal()
        {
            if (navegadores.Count == 0) return;
            if (instalado && !HaNavegadorNovo())
            {
                btnPrincipal.Text = "Abrir a Integra";
                return;
            }
            btnPrincipal.Text = "Instalar e abrir a Integra";
        }

        private void EstilizarBotoesPrincipais(bool livre)
        {
            bool podePrincipal = livre && navegadores.Count > 0;
            btnPrincipal.Enabled = podePrincipal;
            if (podePrincipal)
            {
                btnPrincipal.BackColor = Cores.Navy;
                btnPrincipal.ForeColor = Color.White;
            }
            else
            {
                // Fundo claro no botão desligado: o texto cinza do Windows fica legível.
                btnPrincipal.BackColor = Cores.CremeClaro;
                btnPrincipal.ForeColor = Cores.Suave;
            }
            btnComoUsar.Enabled = livre;
            btnComoUsar.BackColor = Cores.Fundo;
            btnComoUsar.ForeColor = Cores.Navy;
            btnRemover.Enabled = livre;
            btnMarcarTodos.Enabled = livre && caixas.Count > 0;
            btnDesmarcarTodos.Enabled = livre && caixas.Count > 0;
        }

        private void DefinirOcupado(bool valor)
        {
            ocupado = valor;
            Cursor = valor ? Cursors.AppStarting : Cursors.Default;
            foreach (CheckBox caixa in caixas.Values) caixa.Enabled = !valor;
            EstilizarBotoesPrincipais(!valor);
            UseWaitCursor = valor;
        }

        private void MostrarErro(string mensagem)
        {
            DefinirOcupado(false);
            lblStatus.ForeColor = Cores.Vermelho;
            lblStatus.Text = "Não foi possível abrir a Integra.";
            lblDetalhe.Text = mensagem;
            MessageBox.Show(this, mensagem, "Integra", MessageBoxButtons.OK, MessageBoxIcon.Warning);
        }

        private void IniciarFluxo()
        {
            if (ocupado) return;
            timerFechar.Stop();
            List<NavegadorInfo> selecionados = Selecionados();
            if (selecionados.Count == 0)
            {
                if (navegadores.Count == 0) return;
                lblStatus.ForeColor = Cores.Vermelho;
                lblStatus.Text = "Marque pelo menos um navegador.";
                lblDetalhe.Text = "Escolha na lista acima em quais navegadores você quer usar a Integra e clique no botão de novo.";
                return;
            }

            DefinirOcupado(true);
            lblStatus.ForeColor = Cores.Navy;
            lblStatus.Text = "Preparando a Integra...";
            lblDetalhe.Text = "Aguarde um momentinho. Na primeira vez, isso pode levar alguns segundos.";
            List<string> anteriores = new List<string>(selecaoAnterior);

            worker = new BackgroundWorker();
            worker.WorkerReportsProgress = true;
            worker.DoWork += delegate(object origem, DoWorkEventArgs args)
            {
                BackgroundWorker bg = (BackgroundWorker)origem;
                Fluxo fluxo = new Fluxo(delegate(string texto) { bg.ReportProgress(0, texto); });
                args.Result = fluxo.Preparar(selecionados, anteriores);
            };
            worker.ProgressChanged += delegate(object origem, ProgressChangedEventArgs args)
            {
                if (args.UserState != null) lblDetalhe.Text = args.UserState.ToString();
            };
            worker.RunWorkerCompleted += delegate(object origem, RunWorkerCompletedEventArgs args)
            {
                if (args.Error != null)
                {
                    MostrarErro(Mensagens.Explicar(args.Error));
                    return;
                }
                ResultadoFluxo resultado = args.Result as ResultadoFluxo;
                if (resultado == null)
                {
                    MostrarErro("Algo deu errado ao preparar a Integra. Tente de novo.");
                    return;
                }

                // Primeiro o passo a passo dos navegadores manuais; depois os
                // navegadores automáticos abrem, para as janelas não competirem.
                for (int i = 0; i < resultado.Guias.Count; i++)
                {
                    NavegadorInfo nav = resultado.Guias[i];
                    using (FormGuia guia = new FormGuia(nav, nav.Automatico))
                    {
                        guia.ShowDialog(this);
                    }
                }

                try
                {
                    new Fluxo(null).AbrirNavegadores(resultado.ParaAbrir);
                }
                catch (Exception ex)
                {
                    MostrarErro(Mensagens.Explicar(ex));
                    return;
                }

                selecaoAnterior.Clear();
                for (int i = 0; i < selecionados.Count; i++) selecaoAnterior.Add(selecionados[i].Id);
                instalado = true;
                AtualizarTela();
                DefinirOcupado(false);

                if (resultado.ParaAbrir.Count == 1)
                {
                    lblStatus.Text = "Pronto! A Integra abriu no " + resultado.ParaAbrir[0].Nome + ".";
                    lblDetalhe.Text = "Da próxima vez, use o atalho Integra que ficou na área de trabalho.";
                }
                else if (resultado.ParaAbrir.Count > 1)
                {
                    List<string> nomes = new List<string>();
                    for (int i = 0; i < resultado.ParaAbrir.Count; i++) nomes.Add(resultado.ParaAbrir[i].Nome);
                    lblStatus.Text = "Pronto! A Integra abriu em " + ListaEmPortugues(nomes) + ".";
                    lblDetalhe.Text = "Da próxima vez, use o atalho Integra que ficou na área de trabalho.";
                }
                else
                {
                    lblStatus.Text = "Pronto! Siga o passo a passo para instalar a Integra.";
                    lblDetalhe.Text = "Termine os passos na tela do navegador. Da próxima vez, use o atalho Integra que ficou na área de trabalho.";
                }
                EstilizarBotoesPrincipais(false);
                foreach (CheckBox caixa in caixas.Values) caixa.Enabled = false;
                timerFechar.Start();
            };
            worker.RunWorkerAsync();
        }

        private static string ListaEmPortugues(List<string> itens)
        {
            if (itens.Count == 1) return itens[0];
            if (itens.Count == 2) return itens[0] + " e " + itens[1];
            return string.Join(", ", itens.ToArray(), 0, itens.Count - 1) + " e " + itens[itens.Count - 1];
        }

        private void Remover()
        {
            if (ocupado) return;
            DialogResult resposta = MessageBox.Show(
                this,
                "Remover a Integra deste computador?\r\n\r\nOs atalhos, a extensão copiada e os perfis separados da Integra (Edge, Brave e Opera) serão apagados. Os seus navegadores normais e os seus outros arquivos não são alterados.",
                "Remover a Integra",
                MessageBoxButtons.YesNo,
                MessageBoxIcon.Question,
                MessageBoxDefaultButton.Button2);
            if (resposta != DialogResult.Yes) return;
            try
            {
                Remocao.Remover();
                MessageBox.Show(this, "A Integra foi removida deste computador. Os seus navegadores e os seus outros arquivos continuam iguais.", "Integra", MessageBoxButtons.OK, MessageBoxIcon.Information);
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
                    Fluxo fluxo = new Fluxo(null);
                    ResultadoFluxo resultado = fluxo.PrepararPeloAtalho();
                    if (resultado.ParaAbrir.Count > 0)
                    {
                        fluxo.AbrirNavegadores(resultado.ParaAbrir);
                    }
                    else if (resultado.Guias.Count > 0)
                    {
                        NavegadorInfo nav = resultado.Guias[0];
                        using (FormGuia guia = new FormGuia(nav, nav.Automatico))
                        {
                            guia.StartPosition = FormStartPosition.CenterScreen;
                            guia.ShowDialog();
                        }
                    }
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
