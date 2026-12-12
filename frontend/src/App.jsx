import React, { useState, useEffect, useRef } from 'react';
import {
  FileText,
  Upload,
  Trash2,
  Send,
  ShieldAlert,
  MessageSquare,
  LogOut,
  Menu,
  X,
  CheckCircle2,
  AlertTriangle,
  Info,
  Sparkles,
  BookOpen,
  ChevronDown,
  ChevronUp,
  Lock,
  UserPlus,
  LogIn,
  Layers,
  Tag,
  Download,
  Printer,
  RotateCcw
} from 'lucide-react';

const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8001";

const DEFAULT_WELCOME_MSG = {
  role: 'assistant',
  content:
    'Merhaba! Ben DocuMind AI. Sol menüden PDF, Word (.docx) veya Metin (.txt) dokümanlarınızı yükleyebilir ve içerikleri hakkında kaynak atıflı sorular sorabilirsiniz.',
  sources: []
};

export default function App() {
  // Auth State
  const [token, setToken] = useState(localStorage.getItem('documind_token') || '');
  const [username, setUsername] = useState(localStorage.getItem('documind_user') || '');
  const [authMode, setAuthMode] = useState('login');
  const [authForm, setAuthForm] = useState({ kullanici_adi: '', email: '', sifre: '' });
  const [authError, setAuthError] = useState('');
  const [authSuccess, setAuthSuccess] = useState('');
  const [authLoading, setAuthLoading] = useState(false);

  // App State
  const [documents, setDocuments] = useState([]);
  const [selectedDoc, setSelectedDoc] = useState('ALL');
  const [activeTab, setActiveTab] = useState('chat');
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [uploading, setUploading] = useState(false);

  // Chat State
  const [messages, setMessages] = useState([DEFAULT_WELCOME_MSG]);
  const [question, setQuestion] = useState('');
  const [detailedMode, setDetailedMode] = useState(false);
  const [asking, setAsking] = useState(false);
  const [expandedSources, setExpandedSources] = useState({});
  const chatEndRef = useRef(null);

  // Risk Analysis State
  const [focusArea, setFocusArea] = useState('');
  const [riskReport, setRiskReport] = useState(null);
  const [analyzingRisk, setAnalyzingRisk] = useState(false);
  const [riskStatusText, setRiskStatusText] = useState('Risk Taramasını Başlat');
  const [riskError, setRiskError] = useState('');

  useEffect(() => {
    if (token) {
      fetchDocuments();
    }
  }, [token]);

  useEffect(() => {
    if (token) {
      fetchChatHistory(selectedDoc);
    }
  }, [token, selectedDoc]);

  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, asking]);

  const handleLogout = () => {
    localStorage.removeItem('documind_token');
    localStorage.removeItem('documind_user');
    setToken('');
    setUsername('');
    setDocuments([]);
    setRiskReport(null);
    setMessages([DEFAULT_WELCOME_MSG]);
  };

  const handleAuthSubmit = async (e) => {
    e.preventDefault();
    setAuthError('');
    setAuthSuccess('');
    setAuthLoading(true);

    try {
      if (authMode === 'register') {
        const res = await fetch(`${API_URL}/kayit-ol`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(authForm)
        });
        const data = await res.json();
        if (!res.ok) throw new Error(data.detail || 'Kayıt başarısız.');
        setAuthSuccess('Hesabınız oluşturuldu! Şimdi giriş yapabilirsiniz.');
        setAuthMode('login');
      } else {
        const formBody = new URLSearchParams();
        formBody.append('username', authForm.kullanici_adi);
        formBody.append('password', authForm.sifre);

        const res = await fetch(`${API_URL}/giris-yap`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
          body: formBody
        });
        const data = await res.json();
        if (!res.ok) throw new Error(data.detail || 'Giriş başarısız.');

        localStorage.setItem('documind_token', data.access_token);
        localStorage.setItem('documind_user', data.kullanici_adi);
        setToken(data.access_token);
        setUsername(data.kullanici_adi);
      }
    } catch (err) {
      setAuthError(err.message);
    } finally {
      setAuthLoading(false);
    }
  };

  const fetchDocuments = async () => {
    try {
      const res = await fetch(`${API_URL}/dokumanlar`, {
        headers: { Authorization: `Bearer ${token}` }
      });
      if (res.status === 401) {
        handleLogout();
        return;
      }
      const data = await res.json();
      if (res.ok) {
        const normalizedDocs = (data.dokumanlar || []).map((item) =>
          typeof item === 'string' ? { dokuman_id: item, parca_sayisi: null } : item
        );
        setDocuments(normalizedDocs);
      }
    } catch (err) {
      console.error('Dokümanlar alınamadı:', err);
    }
  };

  const fetchChatHistory = async (docScope) => {
    try {
      const queryParam = docScope !== 'ALL' ? `?dokuman_id=${encodeURIComponent(docScope)}` : '';
      const res = await fetch(`${API_URL}/sohbet-gecmisi${queryParam}`, {
        headers: { Authorization: `Bearer ${token}` }
      });
      if (!res.ok) return;
      const data = await res.json();
      if (data.mesajlar && data.mesajlar.length > 0) {
        setMessages(data.mesajlar);
      } else {
        setMessages([DEFAULT_WELCOME_MSG]);
      }
      setExpandedSources({});
    } catch (err) {
      console.error('Sohbet geçmişi alınamadı:', err);
    }
  };

  const handleClearChatHistory = async () => {
    const scopeLabel = selectedDoc === 'ALL' ? 'Tüm Dokümanlar' : selectedDoc;
    if (!window.confirm(`"${scopeLabel}" kapsamındaki sohbet geçmişini silmek istediğinize emin misiniz?`)) return;

    try {
      const queryParam = selectedDoc !== 'ALL' ? `?dokuman_id=${encodeURIComponent(selectedDoc)}` : '';
      const res = await fetch(`${API_URL}/sohbet-gecmisi${queryParam}`, {
        method: 'DELETE',
        headers: { Authorization: `Bearer ${token}` }
      });
      if (res.ok) {
        setMessages([DEFAULT_WELCOME_MSG]);
        setExpandedSources({});
      }
    } catch (err) {
      alert('Sohbet geçmişi temizlenemedi.');
    }
  };

  const handleFileUpload = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;

    setUploading(true);
    const formData = new FormData();
    formData.append('dosya', file);

    try {
      const res = await fetch(`${API_URL}/dokuman-yukle`, {
        method: 'POST',
        headers: { Authorization: `Bearer ${token}` },
        body: formData
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || 'Yükleme hatası.');

      await fetchDocuments();
      setSelectedDoc(file.name);
      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          content: `**${file.name}** başarıyla indekslendi (${data.toplam_parca} parça). Artık bu doküman hakkında soru sorabilir veya risk analizi başlatabilirsiniz.`,
          sources: []
        }
      ]);
    } catch (err) {
      alert(`Hata: ${err.message}`);
    } finally {
      setUploading(false);
      e.target.value = '';
    }
  };

  const handleDeleteDoc = async (docName, e) => {
    e.stopPropagation();
    if (!window.confirm(`"${docName}" dokümanını silmek istediğinize emin misiniz?`)) return;

    try {
      const res = await fetch(`${API_URL}/dokuman-sil/${encodeURIComponent(docName)}`, {
        method: 'DELETE',
        headers: { Authorization: `Bearer ${token}` }
      });
      if (res.ok) {
        if (selectedDoc === docName) {
          setSelectedDoc('ALL');
          setRiskReport(null);
        }
        await fetchDocuments();
      }
    } catch (err) {
      alert('Silme işlemi başarısız oldu.');
    }
  };

  const handleAskQuestion = async (e) => {
    e.preventDefault();
    if (!question.trim() || asking) return;

    const currentQ = question.trim();
    setQuestion('');
    setMessages((prev) => [...prev, { role: 'user', content: currentQ }]);
    setAsking(true);

    try {
      const res = await fetch(`${API_URL}/soru-sor`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${token}`
        },
        body: JSON.stringify({
          soru: currentQ,
          dokuman_id: selectedDoc === 'ALL' ? null : selectedDoc,
          detayli_cevap: detailedMode
        })
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || 'Yanıt üretilemedi.');

      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          content: data['yapay_zeka_cevabı'],
          sources: data.bulunan_alakali_bolumler || []
        }
      ]);
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          content: `⚠️ **Hata:** ${err.message}`,
          sources: []
        }
      ]);
    } finally {
      setAsking(false);
    }
  };

  const handleRunRiskAnalysis = async () => {
    if (selectedDoc === 'ALL') return;
    setAnalyzingRisk(true);
    setRiskError('');
    setRiskReport(null);

    const maxAttempts = 3;
    for (let attempt = 1; attempt <= maxAttempts; attempt++) {
      try {
        setRiskStatusText(
          attempt === 1
            ? 'Doküman Taranıyor...'
            : `Sunucu yoğun, tekrar deneniyor (${attempt}/${maxAttempts})...`
        );

        const payload = { dokuman_id: selectedDoc };
        if (focusArea.trim()) {
          payload.odak_alani = focusArea.trim();
        }

        const res = await fetch(`${API_URL}/risk-analizi`, {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            Authorization: `Bearer ${token}`
          },
          body: JSON.stringify(payload)
        });
        const data = await res.json();

        if (!res.ok) {
          const detailMsg = String(data.detail || '');
          if (
            (res.status === 503 || detailMsg.includes('503') || detailMsg.includes('yoğun')) &&
            attempt < maxAttempts
          ) {
            await new Promise((r) => setTimeout(r, 2500 * attempt));
            continue;
          }
          throw new Error(detailMsg || 'Risk analizi başarısız.');
        }

        setRiskReport(data.risk_raporu);
        break;
      } catch (err) {
        if (attempt === maxAttempts) {
          setRiskError(err.message);
        }
      }
    }

    setAnalyzingRisk(false);
    setRiskStatusText('Risk Taramasını Başlat');
  };

  const handleExportMarkdown = () => {
    if (!riskReport) return;
    const risks = riskReport.tespit_edilen_riskler || [];
    const dateStr = new Date().toLocaleDateString('tr-TR');

    let md = `# DocuMind AI — Kurumsal Risk Analizi Raporu\n\n`;
    md += `- **İncelenen Doküman:** ${selectedDoc}\n`;
    md += `- **Rapor Tarihi:** ${dateStr}\n`;
    md += `- **Analiz Eden Kullanıcı:** ${username}\n`;
    if (focusArea.trim()) md += `- **Odak Alanı:** ${focusArea.trim()}\n`;
    md += `\n---\n\n`;
    md += `## Yönetici Özeti\n\n${riskReport.genel_degerlendirme || ''}\n\n`;
    md += `## Tespit Edilen Risk Maddeleri (${risks.length})\n\n`;

    risks.forEach((r, i) => {
      md += `### ${i + 1}. ${r.baslik} [${r.risk_seviyesi}]\n`;
      if (r.kategori) md += `- **Kategori:** ${r.kategori}\n`;
      if (r.kaynak_sayfa) md += `- **Kaynak Konum:** ${r.kaynak_sayfa}\n`;
      md += `- **Açıklama:** ${r.aciklama}\n`;
      if (r.oneri) md += `- **Öneri:** ${r.oneri}\n`;
      md += `\n`;
    });

    const blob = new Blob([md], { type: 'text/markdown;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = `Risk_Raporu_${selectedDoc.replace(/\.[^/.]+$/, '')}.md`;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    URL.revokeObjectURL(url);
  };

  const handlePrintReport = () => {
    window.print();
  };

  const toggleSource = (msgIndex) => {
    setExpandedSources((prev) => ({ ...prev, [msgIndex]: !prev[msgIndex] }));
  };

  // --- LOGIN / REGISTER SCREEN ---
  if (!token) {
    return (
      <div className="min-h-screen bg-[#090D16] flex items-center justify-center p-4">
        <div className="w-full max-w-md bg-[#111827] border border-slate-800 rounded-2xl p-8 shadow-2xl">
          <div className="flex items-center justify-center gap-3 mb-6">
            <div className="w-12 h-12 rounded-xl bg-gradient-to-br from-blue-500 to-indigo-600 flex items-center justify-center shadow-lg shadow-blue-500/20">
              <FileText className="w-6 h-6 text-white" />
            </div>
            <div>
              <h1 className="text-2xl font-bold text-white tracking-tight">DocuMind AI</h1>
              <p className="text-xs text-slate-400">Kurumsal RAG & Risk Analiz Platformu</p>
            </div>
          </div>

          <div className="grid grid-cols-2 bg-[#090D16] p-1 rounded-xl mb-6 border border-slate-800">
            <button
              type="button"
              onClick={() => { setAuthMode('login'); setAuthError(''); }}
              className={`py-2 text-sm font-medium rounded-lg transition-all flex items-center justify-center gap-2 ${
                authMode === 'login' ? 'bg-blue-600 text-white shadow' : 'text-slate-400 hover:text-white'
              }`}
            >
              <LogIn className="w-4 h-4" /> Giriş Yap
            </button>
            <button
              type="button"
              onClick={() => { setAuthMode('register'); setAuthError(''); }}
              className={`py-2 text-sm font-medium rounded-lg transition-all flex items-center justify-center gap-2 ${
                authMode === 'register' ? 'bg-blue-600 text-white shadow' : 'text-slate-400 hover:text-white'
              }`}
            >
              <UserPlus className="w-4 h-4" /> Kayıt Ol
            </button>
          </div>

          {authError && (
            <div className="mb-4 p-3 rounded-xl bg-red-500/10 border border-red-500/30 text-red-400 text-sm">
              {authError}
            </div>
          )}
          {authSuccess && (
            <div className="mb-4 p-3 rounded-xl bg-emerald-500/10 border border-emerald-500/30 text-emerald-400 text-sm">
              {authSuccess}
            </div>
          )}

          <form onSubmit={handleAuthSubmit} className="space-y-4">
            <div>
              <label className="block text-xs font-medium text-slate-400 mb-1.5">Kullanıcı Adı</label>
              <input
                type="text"
                required
                value={authForm.kullanici_adi}
                onChange={(e) => setAuthForm({ ...authForm, kullanici_adi: e.target.value })}
                className="w-full px-4 py-2.5 bg-[#090D16] border border-slate-800 rounded-xl text-white focus:outline-none focus:border-blue-500 transition"
                placeholder="kullanici_adi"
              />
            </div>

            {authMode === 'register' && (
              <div>
                <label className="block text-xs font-medium text-slate-400 mb-1.5">E-posta Adresi</label>
                <input
                  type="email"
                  required
                  value={authForm.email}
                  onChange={(e) => setAuthForm({ ...authForm, email: e.target.value })}
                  className="w-full px-4 py-2.5 bg-[#090D16] border border-slate-800 rounded-xl text-white focus:outline-none focus:border-blue-500 transition"
                  placeholder="ornek@sirket.com"
                />
              </div>
            )}

            <div>
              <label className="block text-xs font-medium text-slate-400 mb-1.5">Şifre</label>
              <input
                type="password"
                required
                value={authForm.sifre}
                onChange={(e) => setAuthForm({ ...authForm, sifre: e.target.value })}
                className="w-full px-4 py-2.5 bg-[#090D16] border border-slate-800 rounded-xl text-white focus:outline-none focus:border-blue-500 transition"
                placeholder="••••••••"
              />
            </div>

            <button
              type="submit"
              disabled={authLoading}
              className="w-full py-3 bg-gradient-to-r from-blue-600 to-indigo-600 hover:from-blue-500 hover:to-indigo-500 text-white font-semibold rounded-xl shadow-lg shadow-blue-600/20 transition disabled:opacity-50 flex items-center justify-center gap-2"
            >
              <Lock className="w-4 h-4" />
              {authLoading ? 'İşleniyor...' : authMode === 'login' ? 'Çalışma Alanına Gir' : 'Hesap Oluştur'}
            </button>
          </form>
        </div>
      </div>
    );
  }

  // --- MAIN SAAS DASHBOARD ---
  const riskList = riskReport?.tespit_edilen_riskler || [];
  const highCount = riskList.filter((r) => r.risk_seviyesi === 'Yüksek').length;
  const medCount = riskList.filter((r) => r.risk_seviyesi === 'Orta').length;
  const lowCount = riskList.filter((r) => r.risk_seviyesi === 'Düşük').length;

  return (
    <div className="min-h-screen bg-[#090D16] text-slate-100 flex overflow-hidden">
      {/* Mobile Sidebar Backdrop */}
      {sidebarOpen && (
        <div
          className="fixed inset-0 bg-black/60 z-20 lg:hidden print:hidden"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      {/* Sidebar */}
      <aside
        className={`fixed lg:static inset-y-0 left-0 z-30 w-72 bg-[#0D1320] border-r border-slate-800/80 flex flex-col transition-transform duration-200 print:hidden ${
          sidebarOpen ? 'translate-x-0' : '-translate-x-full lg:translate-x-0'
        }`}
      >
        {/* Brand Header */}
        <div className="p-5 border-b border-slate-800/80 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 rounded-lg bg-gradient-to-br from-blue-500 to-indigo-600 flex items-center justify-center">
              <FileText className="w-5 h-5 text-white" />
            </div>
            <div>
              <h1 className="font-bold text-white leading-tight">DocuMind AI</h1>
              <span className="text-[11px] text-emerald-400 flex items-center gap-1">
                <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-pulse" /> {username}
              </span>
            </div>
          </div>
          <button onClick={() => setSidebarOpen(false)} className="lg:hidden text-slate-400 hover:text-white">
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Upload Dropzone */}
        <div className="p-4">
          <label className="flex flex-col items-center justify-center w-full h-28 border-2 border-dashed border-slate-700 hover:border-blue-500 rounded-xl cursor-pointer bg-[#111827]/60 hover:bg-[#111827] transition group">
            <Upload className={`w-6 h-6 mb-2 ${uploading ? 'text-blue-400 animate-bounce' : 'text-slate-400 group-hover:text-blue-400'}`} />
            <span className="text-xs font-medium text-slate-300">
              {uploading ? 'Doküman İndeksleniyor...' : 'Yeni Doküman Yükle'}
            </span>
            <span className="text-[10px] text-slate-500 mt-0.5">.PDF • .DOCX • .TXT</span>
            <input
              type="file"
              accept=".pdf,.docx,.txt"
              onChange={handleFileUpload}
              disabled={uploading}
              className="hidden"
            />
          </label>
        </div>

        {/* Document Vault */}
        <div className="px-4 flex-1 overflow-y-auto">
          <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-500 mb-2 px-2">
            Doküman Kasası ({documents.length})
          </div>

          <div className="space-y-1">
            <button
              onClick={() => { setSelectedDoc('ALL'); setRiskReport(null); setSidebarOpen(false); }}
              className={`w-full flex items-center gap-2.5 px-3 py-2.5 rounded-xl text-sm transition ${
                selectedDoc === 'ALL'
                  ? 'bg-blue-600/15 text-blue-400 border border-blue-500/30 font-medium'
                  : 'text-slate-400 hover:bg-slate-800/50 hover:text-slate-200'
              }`}
            >
              <Layers className="w-4 h-4 shrink-0" />
              <span className="truncate">Tüm Dokümanlar</span>
            </button>

            {documents.map((docObj) => {
              const docName = docObj.dokuman_id;
              return (
                <div
                  key={docName}
                  onClick={() => { setSelectedDoc(docName); setRiskReport(null); setSidebarOpen(false); }}
                  className={`group w-full flex items-center justify-between px-3 py-2.5 rounded-xl text-sm cursor-pointer transition ${
                    selectedDoc === docName
                      ? 'bg-blue-600/15 text-blue-400 border border-blue-500/30 font-medium'
                      : 'text-slate-400 hover:bg-slate-800/50 hover:text-slate-200'
                  }`}
                >
                  <div className="flex items-center gap-2.5 min-w-0">
                    <FileText className="w-4 h-4 shrink-0" />
                    <span className="truncate">{docName}</span>
                  </div>
                  <div className="flex items-center gap-1.5 shrink-0">
                    {docObj.parca_sayisi !== null && (
                      <span className="text-[10px] px-1.5 py-0.5 rounded bg-slate-800 text-slate-400">
                        {docObj.parca_sayisi}
                      </span>
                    )}
                    <button
                      onClick={(e) => handleDeleteDoc(docName, e)}
                      className="opacity-0 group-hover:opacity-100 p-1 text-slate-500 hover:text-red-400 transition"
                      title="Dokümanı Sil"
                    >
                      <Trash2 className="w-3.5 h-3.5" />
                    </button>
                  </div>
                </div>
              );
            })}
          </div>
        </div>

        {/* Logout */}
        <div className="p-4 border-t border-slate-800/80">
          <button
            onClick={handleLogout}
            className="w-full py-2.5 px-4 rounded-xl bg-slate-800/60 hover:bg-red-500/15 text-slate-300 hover:text-red-400 border border-slate-700/60 hover:border-red-500/30 text-sm font-medium flex items-center justify-center gap-2 transition"
          >
            <LogOut className="w-4 h-4" /> Güvenli Çıkış
          </button>
        </div>
      </aside>

      {/* Main Content */}
      <main className="flex-1 flex flex-col h-screen overflow-hidden print:h-auto print:overflow-visible">
        {/* Top Navbar */}
        <header className="h-16 border-b border-slate-800/80 bg-[#0D1320]/70 backdrop-blur px-4 lg:px-8 flex items-center justify-between shrink-0 print:hidden">
          <div className="flex items-center gap-3 min-w-0">
            <button
              onClick={() => setSidebarOpen(true)}
              className="lg:hidden p-2 rounded-lg bg-slate-800 text-slate-300"
            >
              <Menu className="w-5 h-5" />
            </button>
            <div className="truncate">
              <span className="text-xs text-slate-400">Aktif Kapsam: </span>
              <span className="text-sm font-semibold text-blue-400">
                {selectedDoc === 'ALL' ? `Tüm Dokümanlar (${documents.length})` : selectedDoc}
              </span>
            </div>
          </div>

          <div className="flex items-center gap-2">
            {activeTab === 'chat' && messages.length > 1 && (
              <button
                onClick={handleClearChatHistory}
                title="Bu kapsamdaki sohbet geçmişini temizle"
                className="px-3 py-1.5 rounded-xl bg-slate-800/70 hover:bg-red-500/15 text-slate-400 hover:text-red-400 border border-slate-700/60 text-xs font-medium flex items-center gap-1.5 transition"
              >
                <RotateCcw className="w-3.5 h-3.5" />
                <span className="hidden sm:inline">Geçmişi Temizle</span>
              </button>
            )}

            {/* Mode Switcher */}
            <div className="flex bg-[#090D16] p-1 rounded-xl border border-slate-800">
              <button
                onClick={() => setActiveTab('chat')}
                className={`px-3.5 py-1.5 rounded-lg text-xs sm:text-sm font-medium flex items-center gap-2 transition ${
                  activeTab === 'chat' ? 'bg-blue-600 text-white shadow' : 'text-slate-400 hover:text-white'
                }`}
              >
                <MessageSquare className="w-4 h-4" />
                <span>Soru & Cevap</span>
              </button>
              <button
                onClick={() => setActiveTab('risk')}
                className={`px-3.5 py-1.5 rounded-lg text-xs sm:text-sm font-medium flex items-center gap-2 transition ${
                  activeTab === 'risk' ? 'bg-indigo-600 text-white shadow' : 'text-slate-400 hover:text-white'
                }`}
              >
                <ShieldAlert className="w-4 h-4" />
                <span>Risk Analizi</span>
              </button>
            </div>
          </div>
        </header>

        {/* TAB 1: RAG CHAT */}
        {activeTab === 'chat' && (
          <div className="flex-1 flex flex-col overflow-hidden">
            <div className="flex-1 overflow-y-auto p-4 lg:p-8 space-y-6">
              {messages.map((msg, idx) => (
                <div
                  key={idx}
                  className={`flex flex-col max-w-3xl ${
                    msg.role === 'user' ? 'ml-auto items-end' : 'mr-auto items-start'
                  }`}
                >
                  <div
                    className={`px-5 py-4 rounded-2xl text-sm leading-relaxed whitespace-pre-wrap ${
                      msg.role === 'user'
                        ? 'bg-blue-600 text-white rounded-br-sm shadow-lg shadow-blue-600/10'
                        : 'bg-[#111827] border border-slate-800 text-slate-200 rounded-bl-sm'
                    }`}
                  >
                    {msg.content}
                  </div>

                  {/* Sources Accordion */}
                  {msg.sources && msg.sources.length > 0 && (
                    <div className="mt-2 w-full">
                      <button
                        onClick={() => toggleSource(idx)}
                        className="text-xs text-slate-400 hover:text-blue-400 flex items-center gap-1.5 py-1 px-2 rounded-lg hover:bg-slate-800/40 transition"
                      >
                        <BookOpen className="w-3.5 h-3.5" />
                        <span>Doğrulanmış Kaynaklar ({msg.sources.length})</span>
                        {expandedSources[idx] ? <ChevronUp className="w-3.5 h-3.5" /> : <ChevronDown className="w-3.5 h-3.5" />}
                      </button>

                      {expandedSources[idx] && (
                        <div className="mt-2 space-y-2 pl-2 border-l-2 border-blue-500/40">
                          {msg.sources.map((src, sIdx) => (
                            <div key={sIdx} className="p-3 rounded-xl bg-[#0D1320] border border-slate-800/80 text-xs">
                              <div className="font-semibold text-blue-400 mb-1">
                                {src.kaynak} • Sayfa/Bölüm {src.sayfa}
                              </div>
                              <p className="text-slate-400 line-clamp-3">{src.metin}</p>
                            </div>
                          ))}
                        </div>
                      )}
                    </div>
                  )}
                </div>
              ))}

              {asking && (
                <div className="flex items-center gap-2 text-sm text-slate-400">
                  <Sparkles className="w-4 h-4 text-blue-400 animate-spin" />
                  <span>Dokümanlar taranıyor ve kaynaklı yanıt oluşturuluyor...</span>
                </div>
              )}
              <div ref={chatEndRef} />
            </div>

            {/* Chat Input Box */}
            <div className="p-4 lg:px-8 lg:pb-6 bg-gradient-to-t from-[#090D16] via-[#090D16] to-transparent">
              <form onSubmit={handleAskQuestion} className="max-w-3xl mx-auto">
                <div className="bg-[#111827] border border-slate-800 focus-within:border-blue-500/60 rounded-2xl p-2 shadow-xl transition">
                  <div className="flex items-center gap-2">
                    <input
                      type="text"
                      value={question}
                      onChange={(e) => setQuestion(e.target.value)}
                      placeholder={
                        documents.length === 0
                          ? 'Önce sol menüden bir doküman (.pdf, .docx, .txt) yükleyin...'
                          : 'Doküman hakkında bir soru sorun...'
                      }
                      disabled={documents.length === 0 || asking}
                      className="flex-1 bg-transparent px-3 py-2 text-sm text-white placeholder-slate-500 focus:outline-none"
                    />
                    <button
                      type="submit"
                      disabled={!question.trim() || asking || documents.length === 0}
                      className="p-2.5 rounded-xl bg-blue-600 hover:bg-blue-500 disabled:bg-slate-800 disabled:text-slate-600 text-white transition"
                    >
                      <Send className="w-4 h-4" />
                    </button>
                  </div>
                  <div className="flex items-center justify-between px-3 pt-2 pb-1 border-t border-slate-800/60 mt-1">
                    <label className="flex items-center gap-2 text-xs text-slate-400 cursor-pointer select-none">
                      <input
                        type="checkbox"
                        checked={detailedMode}
                        onChange={(e) => setDetailedMode(e.target.checked)}
                        className="rounded border-slate-700 bg-slate-900 text-blue-600 focus:ring-0"
                      />
                      Derinlemesine analiz modu
                    </label>
                    <span className="text-[11px] text-slate-500">Kalıcı Oturum • Gemini RAG</span>
                  </div>
                </div>
              </form>
            </div>
          </div>
        )}

        {/* TAB 2: RISK ANALYSIS */}
        {activeTab === 'risk' && (
          <div className="flex-1 overflow-y-auto p-4 lg:p-8 print:overflow-visible print:p-0">
            <div className="max-w-4xl mx-auto space-y-6">
              <div className="bg-[#111827] border border-slate-800 rounded-2xl p-6 print:hidden">
                <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
                  <div>
                    <span className="text-xs font-semibold uppercase tracking-wider text-indigo-400">
                      Hedef Doküman
                    </span>
                    <h2 className="text-lg font-bold text-white mt-0.5">
                      {selectedDoc === 'ALL' ? 'Lütfen sol menüden tek bir doküman seçin' : selectedDoc}
                    </h2>
                  </div>

                  <button
                    onClick={handleRunRiskAnalysis}
                    disabled={selectedDoc === 'ALL' || analyzingRisk}
                    className="px-5 py-2.5 rounded-xl bg-gradient-to-r from-indigo-600 to-purple-600 hover:from-indigo-500 hover:to-purple-500 disabled:opacity-40 text-white text-sm font-semibold flex items-center justify-center gap-2 shadow-lg shadow-indigo-600/20 transition"
                  >
                    <Sparkles className={`w-4 h-4 ${analyzingRisk ? 'animate-spin' : ''}`} />
                    {riskStatusText}
                  </button>
                </div>

                <div className="mt-4">
                  <input
                    type="text"
                    value={focusArea}
                    onChange={(e) => setFocusArea(e.target.value)}
                    placeholder="Odak Alanı (Opsiyonel) - Örn: Cezai şartlar, belirsiz ifadeler, eksik tanımlar..."
                    className="w-full px-4 py-2.5 bg-[#090D16] border border-slate-800 rounded-xl text-sm text-white placeholder-slate-500 focus:outline-none focus:border-indigo-500"
                  />
                </div>
              </div>

              {riskError && (
                <div className="p-4 rounded-xl bg-red-500/10 border border-red-500/30 text-red-400 text-sm">
                  {riskError}
                </div>
              )}

              {riskReport && (
                <div className="space-y-6">
                  {/* Export Action Bar */}
                  <div className="flex flex-wrap items-center justify-between gap-3 bg-[#111827] border border-slate-800 px-5 py-3.5 rounded-2xl print:hidden">
                    <div className="text-xs text-slate-400">
                      Rapor Hazır • <span className="text-slate-200 font-medium">{selectedDoc}</span>
                    </div>
                    <div className="flex items-center gap-2">
                      <button
                        onClick={handleExportMarkdown}
                        className="px-3.5 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-200 text-xs font-medium flex items-center gap-1.5 border border-slate-700 transition"
                      >
                        <Download className="w-3.5 h-3.5 text-blue-400" />
                        Markdown (.md) İndir
                      </button>
                      <button
                        onClick={handlePrintReport}
                        className="px-3.5 py-2 rounded-xl bg-indigo-600/20 hover:bg-indigo-600/30 text-indigo-300 text-xs font-medium flex items-center gap-1.5 border border-indigo-500/30 transition"
                      >
                        <Printer className="w-3.5 h-3.5" />
                        PDF / Yazdır
                      </button>
                    </div>
                  </div>

                  {/* Print Header */}
                  <div className="hidden print:block border-b pb-4 mb-4">
                    <h1 className="text-2xl font-bold text-black">DocuMind AI — Risk Analizi Raporu</h1>
                    <p className="text-sm text-gray-600">
                      Doküman: {selectedDoc} • Tarih: {new Date().toLocaleDateString('tr-TR')}
                    </p>
                  </div>

                  {/* Metrics */}
                  <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
                    <div className="bg-[#111827] border border-slate-800 p-4 rounded-2xl">
                      <div className="text-xs text-slate-400">Toplam Bulgu</div>
                      <div className="text-2xl font-bold text-white mt-1">{riskList.length}</div>
                    </div>
                    <div className="bg-[#111827] border border-red-500/20 p-4 rounded-2xl">
                      <div className="text-xs text-red-400">Yüksek Risk</div>
                      <div className="text-2xl font-bold text-red-400 mt-1">{highCount}</div>
                    </div>
                    <div className="bg-[#111827] border border-amber-500/20 p-4 rounded-2xl">
                      <div className="text-xs text-amber-400">Orta Risk</div>
                      <div className="text-2xl font-bold text-amber-400 mt-1">{medCount}</div>
                    </div>
                    <div className="bg-[#111827] border border-emerald-500/20 p-4 rounded-2xl">
                      <div className="text-xs text-emerald-400">Düşük Risk</div>
                      <div className="text-2xl font-bold text-emerald-400 mt-1">{lowCount}</div>
                    </div>
                  </div>

                  {/* Executive Summary */}
                  <div className="bg-[#111827] border border-slate-800 p-6 rounded-2xl">
                    <h3 className="text-sm font-semibold uppercase tracking-wider text-indigo-400 mb-2">
                      Yönetici Özeti
                    </h3>
                    <p className="text-sm text-slate-300 leading-relaxed">
                      {riskReport.genel_degerlendirme || 'Genel değerlendirme bilgisi üretilmedi.'}
                    </p>
                  </div>

                  {/* Risk Items */}
                  <div className="space-y-3">
                    <h3 className="text-sm font-semibold text-slate-300 px-1">
                      Tespit Edilen Risk Maddeleri ({riskList.length})
                    </h3>

                    {riskList.length === 0 ? (
                      <div className="bg-[#111827] border border-slate-800 p-6 rounded-2xl text-sm text-slate-400 text-center">
                        Belirtilen odak alanında kritik bir risk maddesi tespit edilmedi.
                      </div>
                    ) : (
                      riskList.map((risk, idx) => {
                        const isHigh = risk.risk_seviyesi === 'Yüksek';
                        const isMed = risk.risk_seviyesi === 'Orta';
                        const badgeStyle = isHigh
                          ? 'bg-red-500/15 text-red-400 border-red-500/30'
                          : isMed
                          ? 'bg-amber-500/15 text-amber-400 border-amber-500/30'
                          : 'bg-emerald-500/15 text-emerald-400 border-emerald-500/30';

                        return (
                          <div
                            key={idx}
                            className="bg-[#111827] border border-slate-800 p-5 rounded-2xl space-y-3"
                          >
                            <div className="flex flex-wrap items-center justify-between gap-2">
                              <div className="flex items-center gap-2">
                                {isHigh ? (
                                  <AlertTriangle className="w-4 h-4 text-red-400 shrink-0" />
                                ) : isMed ? (
                                  <Info className="w-4 h-4 text-amber-400 shrink-0" />
                                ) : (
                                  <CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0" />
                                )}
                                <span className="font-semibold text-white text-sm">{risk.baslik}</span>
                              </div>

                              <div className="flex items-center gap-2">
                                {risk.kategori && (
                                  <span className="text-[11px] px-2.5 py-0.5 rounded-full bg-slate-800 text-slate-300 border border-slate-700 flex items-center gap-1">
                                    <Tag className="w-3 h-3" /> {risk.kategori}
                                  </span>
                                )}
                                {risk.kaynak_sayfa && (
                                  <span className="text-[11px] px-2.5 py-0.5 rounded-full bg-blue-500/10 text-blue-400 border border-blue-500/20">
                                    {risk.kaynak_sayfa}
                                  </span>
                                )}
                                <span className={`text-xs px-2.5 py-0.5 rounded-full border font-medium ${badgeStyle}`}>
                                  {risk.risk_seviyesi}
                                </span>
                              </div>
                            </div>

                            <p className="text-sm text-slate-300 leading-relaxed">{risk.aciklama}</p>

                            {risk.oneri && (
                              <div className="p-3 rounded-xl bg-indigo-500/10 border border-indigo-500/20 text-xs text-indigo-300">
                                <span className="font-semibold text-indigo-400">Öneri: </span>
                                {risk.oneri}
                              </div>
                            )}
                          </div>
                        );
                      })
                    )}
                  </div>
                </div>
              )}
            </div>
          </div>
        )}
      </main>
    </div>
  );
}