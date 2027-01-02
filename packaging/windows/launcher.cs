// Panggung.exe: starts the bundled Python app without a console window, opens it in the browser, and stays in the tray.
// Compiled with the C# compiler that ships with Windows (.NET Framework 4, C# 5), so nothing has to be installed.
using System;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Linq;
using System.Text;
using System.Threading;
using System.Windows.Forms;

static class Program
{
    static readonly string Root = AppDomain.CurrentDomain.BaseDirectory.TrimEnd('\\');
    static readonly string Out = Path.Combine(Root, "out");
    static readonly string AddressFile = Path.Combine(Out, "address.txt");
    static Process server;
    static string address = "";
    static bool closing;

    static Process Python(string arguments)
    {
        string run = Path.Combine(Root, "runtime");
        var s = new ProcessStartInfo(Path.Combine(run, @"python\python.exe"), "-m stage " + arguments)
        {
            WorkingDirectory = Root, UseShellExecute = false, RedirectStandardOutput = true, RedirectStandardError = true,
            CreateNoWindow = true, // node and ffmpeg inherit this hidden console instead of flashing their own
            StandardOutputEncoding = Encoding.UTF8, StandardErrorEncoding = Encoding.UTF8
        };
        s.EnvironmentVariables["PATH"] = Path.Combine(run, "bin") + ";" + Environment.GetEnvironmentVariable("PATH");
        s.EnvironmentVariables["PLAYWRIGHT_BROWSERS_PATH"] = Path.Combine(run, "browsers");
        s.EnvironmentVariables["PYTHONUTF8"] = "1";
        s.EnvironmentVariables["PYTHONUNBUFFERED"] = "1";
        s.EnvironmentVariables["PYTHONNOUSERSITE"] = "1";
        s.EnvironmentVariables.Remove("PYTHONHOME");
        s.EnvironmentVariables.Remove("PYTHONPATH");
        return new Process { StartInfo = s, EnableRaisingEvents = true };
    }

    static void Open(string url) { try { Process.Start(new ProcessStartInfo(url) { UseShellExecute = true }); } catch (Exception e) { MessageBox.Show("Buka alamat ini di peramban: " + url + "\n\n" + e.Message, "Panggung"); } }

    static void Log(string line) { if (line == null) return; lock (AddressFile) { try { File.AppendAllText(Path.Combine(Out, "panggung.log"), line + Environment.NewLine); } catch (IOException) { } } }

    static bool HasModels() { return new[] { "supertonic-3", "whisper-base" }.All(n => File.Exists(Path.Combine(Root, "models", n, ".lengkap"))); }

    /// The voice models are downloaded once. Returns false when the owner closed the window or it failed.
    static bool Download()
    {
        bool done = false; string last = "";
        var f = new Form { Text = "Panggung", ClientSize = new Size(440, 130), FormBorderStyle = FormBorderStyle.FixedDialog, MaximizeBox = false, StartPosition = FormStartPosition.CenterScreen, Icon = Icon.ExtractAssociatedIcon(Application.ExecutablePath), Font = new Font("Segoe UI", 10) };
        var text = new Label { Text = "Mengunduh model suara, sekitar 540 MB.\nHanya sekali, saat pertama kali dibuka.", Location = new Point(20, 18), Size = new Size(400, 48) };
        var bar = new ProgressBar { Location = new Point(20, 76), Size = new Size(400, 22), Maximum = 100 };
        f.Controls.Add(text); f.Controls.Add(bar);
        var p = Python("download-models --needed");
        p.OutputDataReceived += (o, e) =>
        {
            if (e.Data == null) return; Log(e.Data); int n;
            if (e.Data.StartsWith("persen ") && int.TryParse(e.Data.Substring(7), out n)) try { f.BeginInvoke((Action)(() => bar.Value = Math.Max(0, Math.Min(100, n)))); } catch (InvalidOperationException) { }
        };
        p.ErrorDataReceived += (o, e) => { Log(e.Data); if (!string.IsNullOrWhiteSpace(e.Data)) last = e.Data; };
        f.Shown += (o, e) =>
        {
            p.Start(); p.BeginOutputReadLine(); p.BeginErrorReadLine();
            new Thread(() => { p.WaitForExit(); done = p.ExitCode == 0; try { f.BeginInvoke((Action)f.Close); } catch (InvalidOperationException) { } }) { IsBackground = true }.Start();
        };
        f.FormClosing += (o, e) => { if (!p.HasExited) { closing = true; Kill(p); } };
        Application.Run(f);
        if (!done && !closing) MessageBox.Show("Model suara gagal diunduh. Periksa internet, lalu buka Panggung lagi; unduhannya dilanjutkan.\n\n" + last, "Panggung", MessageBoxButtons.OK, MessageBoxIcon.Warning);
        return done;
    }

    static void Kill(Process p)
    {
        try { if (!p.HasExited) Process.Start(new ProcessStartInfo("taskkill", "/T /F /PID " + p.Id) { UseShellExecute = false, CreateNoWindow = true }).WaitForExit(15000); } catch (Exception) { }
    }

    [STAThread]
    static int Main()
    {
        Application.EnableVisualStyles();
        bool first;
        using (new Mutex(true, "Panggung-" + Root.ToLowerInvariant().Replace('\\', '/'), out first))
        {
            if (!first) { if (File.Exists(AddressFile)) Open(File.ReadAllText(AddressFile).Trim()); return 0; }
            try { Directory.CreateDirectory(Out); File.Delete(AddressFile); File.Delete(Path.Combine(Out, "panggung.log")); }
            catch (Exception e) { MessageBox.Show("Panggung tidak bisa menulis di " + Root + ".\n\n" + e.Message, "Panggung"); return 1; }
            if (!HasModels() && !Download()) return 1;

            server = Python("app --no-open");
            var ready = new ManualResetEvent(false);
            server.OutputDataReceived += (o, e) =>
            {
                Log(e.Data); if (e.Data == null || !e.Data.StartsWith("Aplikasi: ")) return;
                address = e.Data.Substring(10).Trim(); File.WriteAllText(AddressFile, address); ready.Set();
            };
            server.ErrorDataReceived += (o, e) => Log(e.Data);
            server.Start(); server.BeginOutputReadLine(); server.BeginErrorReadLine();
            for (int i = 0; i < 600 && !ready.WaitOne(200) && !server.HasExited; i++) { }
            if (address == "") { Kill(server); MessageBox.Show("Panggung gagal dibuka. Rinciannya ada di " + Path.Combine(Out, "panggung.log"), "Panggung", MessageBoxButtons.OK, MessageBoxIcon.Error); return 1; }
            Open(address);

            var menu = new ContextMenuStrip();
            menu.Items.Add("Buka Panggung", null, (o, e) => Open(address));
            menu.Items.Add("Folder video", null, (o, e) => { string d = Path.Combine(Root, "video"); Directory.CreateDirectory(d); Open(d); });
            menu.Items.Add("Tutup", null, (o, e) =>
            {
                if (MessageBox.Show("Tutup Panggung? Video yang sedang dikerjakan ikut berhenti dan bisa dilanjutkan nanti.", "Panggung", MessageBoxButtons.OKCancel) == DialogResult.OK) { closing = true; Application.Exit(); }
            });
            using (var tray = new NotifyIcon { Icon = Icon.ExtractAssociatedIcon(Application.ExecutablePath), Text = "Panggung", ContextMenuStrip = menu, Visible = true })
            {
                tray.DoubleClick += (o, e) => Open(address);
                tray.ShowBalloonTip(4000, "Panggung berjalan", "Dibuka di peramban. Klik kanan ikon ini untuk menutup.", ToolTipIcon.Info);
                var watch = new System.Windows.Forms.Timer { Interval = 1500 };
                watch.Tick += (o, e) => { if (!server.HasExited) return; watch.Stop(); MessageBox.Show("Panggung berhenti sendiri. Rinciannya ada di " + Path.Combine(Out, "panggung.log"), "Panggung", MessageBoxButtons.OK, MessageBoxIcon.Error); Application.Exit(); };
                watch.Start();
                Application.Run();
                tray.Visible = false;
            }
            Kill(server);
            try { File.Delete(AddressFile); } catch (IOException) { }
            return 0;
        }
    }
}
