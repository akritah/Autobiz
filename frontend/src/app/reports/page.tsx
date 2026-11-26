'use client'

import React, { useEffect, useMemo, useState } from 'react';
import { FileText, Download, Search, Calendar, Bot, Loader, RefreshCw, Eye, Settings, Play, X } from 'lucide-react';
import autoTable from 'jspdf-autotable';
import { jsPDF } from 'jspdf';
import { useAuth } from '@/lib/auth-context';
import { reportsApi } from '@/lib/api';

interface ReportSummary {
  id: string;
  title: string;
  type: string;
  created_at: string;
  status: string;
  summary: string;
  prepared_by?: string;
  storage?: string;
}

interface ReportSection {
  heading: string;
  items: string[];
}

interface ReportDetail {
  id: string;
  title: string;
  type: string;
  generated_at: string;
  prepared_by?: string;
  executive_summary: string;
  sections: ReportSection[];
  tables?: Record<string, Array<Record<string, unknown>>>;
  recommendations: string[];
}

interface AutoReportsConfig {
  enabled: boolean;
  frequency: 'daily' | 'weekly';
  time_utc: string;
  weekday: number;
  report_types: string[];
  include_forecast_diagnostics: boolean;
  recipients: string[];
  next_run_utc?: string | null;
  scheduler_ready?: boolean;
  scheduler_error?: string | null;
}

interface AutoReportRun {
  run_id: string;
  status: string;
  trigger: string;
  started_at: string;
  completed_at?: string;
  report_count?: number;
  recipients?: string[];
}

const WEEKDAY_OPTIONS = [
  { value: 0, label: 'Monday' },
  { value: 1, label: 'Tuesday' },
  { value: 2, label: 'Wednesday' },
  { value: 3, label: 'Thursday' },
  { value: 4, label: 'Friday' },
  { value: 5, label: 'Saturday' },
  { value: 6, label: 'Sunday' },
];

const AUTO_REPORT_TYPE_OPTIONS = [
  { id: 'weekly-performance', label: 'Weekly Performance KPI Pack' },
  { id: 'forecast-pricing', label: 'Forecast and Pricing Diagnostics' },
  { id: 'product-revenue', label: 'Product Revenue and Operations Mix' },
];

const DEFAULT_AUTO_REPORTS_CONFIG: AutoReportsConfig = {
  enabled: false,
  frequency: 'weekly',
  time_utc: '09:00',
  weekday: 1,
  report_types: ['weekly-performance', 'forecast-pricing'],
  include_forecast_diagnostics: true,
  recipients: ['demo@example.com'],
  next_run_utc: null,
  scheduler_ready: false,
  scheduler_error: null,
};

export default function ReportsPage() {
  const { authToken, isLoading: authLoading } = useAuth();
  const [reports, setReports] = useState<ReportSummary[]>([]);
  const [selectedReport, setSelectedReport] = useState<ReportDetail | null>(null);
  const [selectedReportId, setSelectedReportId] = useState<string | null>(null);
  const [isGenerating, setIsGenerating] = useState(false);
  const [isLoadingReports, setIsLoadingReports] = useState(false);
  const [isLoadingDetail, setIsLoadingDetail] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedType, setSelectedType] = useState<string>('');
  const [autoReportsOpen, setAutoReportsOpen] = useState(false);
  const [autoReportsConfig, setAutoReportsConfig] = useState<AutoReportsConfig>(DEFAULT_AUTO_REPORTS_CONFIG);
  const [autoReportsRuns, setAutoReportsRuns] = useState<AutoReportRun[]>([]);
  const [autoReportsRecipientsText, setAutoReportsRecipientsText] = useState('demo@example.com');
  const [isLoadingAutoReports, setIsLoadingAutoReports] = useState(false);
  const [isSavingAutoReports, setIsSavingAutoReports] = useState(false);
  const [isTriggeringAutoReports, setIsTriggeringAutoReports] = useState(false);
  const [autoReportsNotice, setAutoReportsNotice] = useState('');
  const [reportNotice, setReportNotice] = useState('');
  const [generateType, setGenerateType] = useState('weekly-performance');

  const loadReports = async (forceRefresh = false) => {
    if (!authToken || authLoading) return;
    setIsLoadingReports(true);
    try {
      const response = await reportsApi.list();
      const list = (response.data?.reports || []) as ReportSummary[];
      if (response.data?.error) {
        setReportNotice(String(response.data.error));
      } else if (response.data?.supabase_connected) {
        setReportNotice('Reports are saving to Supabase.');
      }
      setReports(list);
      if (!selectedReportId && list.length > 0) {
        setSelectedReportId(list[0].id);
      }

      if (forceRefresh && selectedReportId) {
        await loadReportDetail(selectedReportId, true);
      }
    } catch (error) {
      console.error('Failed to load reports:', error);
    } finally {
      setIsLoadingReports(false);
    }
  };

  const loadReportDetail = async (reportId: string, forceRefresh = false) => {
    setIsLoadingDetail(true);
    try {
      const response = await reportsApi.get(reportId);
      setSelectedReport(response.data as ReportDetail);
      setSelectedReportId(reportId);
    } catch (error) {
      console.error('Failed to load report detail:', error);
      if (forceRefresh) {
        setSelectedReport(null);
      }
    } finally {
      setIsLoadingDetail(false);
    }
  };

  useEffect(() => {
    void loadReports(false);
  }, [authToken, authLoading]);

  useEffect(() => {
    if (!selectedReportId) return;
    void loadReportDetail(selectedReportId);
  }, [selectedReportId]);

  const handleGenerateReport = async () => {
    setIsGenerating(true);
    try {
      const response = await reportsApi.generate(generateType || selectedType || 'performance', {
        include_full_tables: true,
        force_refresh: true,
      });
      const generated = response.data?.report as ReportDetail | undefined;
      if (!generated) {
        throw new Error('Report response did not include report data');
      }
      setSelectedReport(generated);
      setSelectedReportId(generated.id);
      const saved = response.data?.supabase_saved
        ? ' Saved to Supabase.'
        : response.data?.supabase_connected === false
          ? ' Supabase is not configured, so this report stayed local.'
          : '';
      setReportNotice(`Generated ${generated.title} from the retail dataset.${saved}`);
      await loadReports(false);
    } catch (error) {
      console.error('Failed to generate report:', error);
      setReportNotice('Report generation failed. Check the backend logs and try again.');
    } finally {
      setIsGenerating(false);
    }
  };

  const handleDownloadPdf = (report: ReportDetail | null) => {
    if (!report) return;

    const doc = new jsPDF({ unit: 'pt', format: 'a4' });
    const pageWidth = doc.internal.pageSize.getWidth();

    doc.setFont('helvetica', 'bold');
    doc.setFontSize(18);
    doc.text(report.title, 40, 50);

    doc.setFont('helvetica', 'normal');
    doc.setFontSize(10);
    doc.text(`Type: ${report.type}`, 40, 72);
    doc.text(`Generated: ${new Date(report.generated_at).toLocaleString()}`, 40, 88);
    if (report.prepared_by) doc.text(`Prepared by: ${report.prepared_by}`, 40, 104);

    doc.setFont('helvetica', 'bold');
    doc.setFontSize(12);
    doc.text('Executive Summary', 40, 128);
    doc.setFont('helvetica', 'normal');
    doc.setFontSize(10);
    const summaryLines = doc.splitTextToSize(report.executive_summary, pageWidth - 80);
    doc.text(summaryLines, 40, 144);

    let y = 144 + summaryLines.length * 12 + 16;

    report.sections.forEach((section) => {
      if (y > 720) {
        doc.addPage();
        y = 50;
      }

      doc.setFont('helvetica', 'bold');
      doc.setFontSize(12);
      doc.text(section.heading, 40, y);
      y += 16;

      doc.setFont('helvetica', 'normal');
      doc.setFontSize(10);
      section.items.forEach((item) => {
        const itemLines = doc.splitTextToSize(`- ${item}`, pageWidth - 90);
        doc.text(itemLines, 50, y);
        y += itemLines.length * 12 + 2;
      });
      y += 10;
    });

    if (report.tables && Object.keys(report.tables).length > 0) {
      Object.entries(report.tables).forEach(([tableName, rows]) => {
        if (!rows || rows.length === 0) return;
        const headers = Object.keys(rows[0]);
        const body = rows.map((r) => headers.map((h) => String(r[h] ?? '')));

        autoTable(doc, {
          startY: y,
          head: [headers],
          body,
          margin: { left: 40, right: 40 },
          styles: { fontSize: 8 },
          headStyles: { fillColor: [22, 163, 74] },
          didDrawPage: (data) => {
            doc.setFont('helvetica', 'bold');
            doc.setFontSize(11);
            doc.text(`Table: ${tableName}`, 40, data.settings.startY - 6);
          },
        });

        y = (doc as unknown as { lastAutoTable?: { finalY?: number } }).lastAutoTable?.finalY || y;
        y += 20;
      });
    }

    if (y > 700) {
      doc.addPage();
      y = 50;
    }
    doc.setFont('helvetica', 'bold');
    doc.setFontSize(12);
    doc.text('Recommendations', 40, y);
    y += 16;
    doc.setFont('helvetica', 'normal');
    doc.setFontSize(10);
    report.recommendations.forEach((item) => {
      const lines = doc.splitTextToSize(`- ${item}`, pageWidth - 90);
      doc.text(lines, 50, y);
      y += lines.length * 12 + 2;
    });

    const filename = `${report.title.replace(/\s+/g, '_').toLowerCase()}.pdf`;
    doc.save(filename);
  };

  const handleQuickDownload = async (reportId: string) => {
    try {
      const response = await reportsApi.get(reportId);
      handleDownloadPdf(response.data as ReportDetail);
    } catch (error) {
      console.error('Failed to download report PDF:', error);
    }
  };

  const showAutoReportNotice = (message: string) => {
    setAutoReportsNotice(message);
    window.setTimeout(() => setAutoReportsNotice(''), 2400);
  };

  const parseRecipients = (raw: string) =>
    raw
      .split(/[\n,;]+/)
      .map((v) => v.trim())
      .filter(Boolean);

  const loadAutoReportsData = async () => {
    setIsLoadingAutoReports(true);
    try {
      const [configResponse, runsResponse] = await Promise.all([
        reportsApi.getAutoReportsConfig(),
        reportsApi.listAutoReportRuns(12),
      ]);

      const configPayload = configResponse.data || {};
      const nextConfig: AutoReportsConfig = {
        ...DEFAULT_AUTO_REPORTS_CONFIG,
        ...configPayload,
      };

      setAutoReportsConfig(nextConfig);
      setAutoReportsRecipientsText((nextConfig.recipients || []).join('\n'));
      setAutoReportsRuns(Array.isArray(runsResponse.data?.runs) ? (runsResponse.data.runs as AutoReportRun[]) : []);
    } catch (error) {
      console.error('Failed to load auto-reports config:', error);
      showAutoReportNotice('Failed to load auto-reports configuration');
    } finally {
      setIsLoadingAutoReports(false);
    }
  };

  const openAutoReportsModal = async () => {
    setAutoReportsOpen(true);
    await loadAutoReportsData();
  };

  const saveAutoReportsConfig = async () => {
    setIsSavingAutoReports(true);
    try {
      const payload = {
        enabled: autoReportsConfig.enabled,
        frequency: autoReportsConfig.frequency,
        time_utc: autoReportsConfig.time_utc,
        weekday: autoReportsConfig.weekday,
        report_types: autoReportsConfig.report_types,
        include_forecast_diagnostics: autoReportsConfig.include_forecast_diagnostics,
        recipients: parseRecipients(autoReportsRecipientsText),
      };

      const response = await reportsApi.updateAutoReportsConfig(payload);
      const nextConfig = {
        ...DEFAULT_AUTO_REPORTS_CONFIG,
        ...(response.data?.config || {}),
      } as AutoReportsConfig;
      setAutoReportsConfig(nextConfig);
      setAutoReportsRecipientsText((nextConfig.recipients || []).join('\n'));
      showAutoReportNotice('Auto-reports schedule updated');
      await loadAutoReportsData();
    } catch (error) {
      console.error('Failed to save auto-reports config:', error);
      showAutoReportNotice('Failed to save auto-reports settings');
    } finally {
      setIsSavingAutoReports(false);
    }
  };

  const triggerAutoReportsNow = async () => {
    setIsTriggeringAutoReports(true);
    try {
      await reportsApi.triggerAutoReports();
      showAutoReportNotice('Auto-report run triggered');
      await Promise.all([loadReports(true), loadAutoReportsData()]);
    } catch (error) {
      console.error('Failed to trigger auto-report run:', error);
      showAutoReportNotice('Auto-report trigger failed');
    } finally {
      setIsTriggeringAutoReports(false);
    }
  };

  const toggleReportType = (reportId: string) => {
    setAutoReportsConfig((prev) => {
      const selected = prev.report_types.includes(reportId)
        ? prev.report_types.filter((id) => id !== reportId)
        : [...prev.report_types, reportId];
      return {
        ...prev,
        report_types: selected.length > 0 ? selected : ['weekly-performance'],
      };
    });
  };

  const filteredReports = useMemo(() => reports.filter(report => {
    const matchesSearch = report.title.toLowerCase().includes(searchQuery.toLowerCase()) ||
                          report.summary.toLowerCase().includes(searchQuery.toLowerCase());
    const matchesType = !selectedType || report.type.toLowerCase() === selectedType.toLowerCase();
    return matchesSearch && matchesType;
  }), [reports, searchQuery, selectedType]);

  const reportTypeOptions = Array.from(new Set(reports.map((r) => r.type)));

  if (authLoading) {
    return (
      <div className="space-y-8">
        <div className="h-40 bg-white/5 rounded-2xl animate-pulse"></div>
      </div>
    );
  }

  return (
    <div className="space-y-8">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h2 className="text-3xl font-bold tracking-tight">Business Reports</h2>
          <p className="text-slate-400 mt-2">Access AI-generated insights and historical performance data.</p>
        </div>
        {reportNotice && (
          <div className="rounded-xl border border-cyan-500/30 bg-cyan-500/10 px-4 py-3 text-sm text-cyan-200">
            {reportNotice}
          </div>
        )}
        <div className="flex flex-wrap items-center gap-3">
        <select
          value={generateType}
          onChange={(e) => setGenerateType(e.target.value)}
          className="px-4 py-2.5 bg-white/5 border border-white/10 rounded-xl text-sm text-slate-100 focus:outline-none focus:ring-1 focus:ring-primary"
        >
          {AUTO_REPORT_TYPE_OPTIONS.map((option) => (
            <option key={option.id} value={option.id}>{option.label}</option>
          ))}
        </select>
        <button 
          onClick={handleGenerateReport}
          disabled={isGenerating}
          className="bg-primary hover:bg-primary/80 disabled:bg-primary/50 text-white px-6 py-2.5 rounded-xl font-semibold transition-all flex items-center gap-2 w-fit"
        >
          {isGenerating ? (
            <>
              <Loader size={18} className="animate-spin" /> Generating...
            </>
          ) : (
            <>
              <FileText size={18} /> Generate New Report
            </>
          )}
        </button>
        </div>
      </div>

      <div className="flex flex-wrap gap-4 items-center p-4 bg-white/5 border border-white/10 rounded-2xl">
        <div className="relative flex-1 min-w-[200px]">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-500" size={16} />
          <input 
            type="text" 
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="Search reports..." 
            className="w-full bg-slate-900 border border-white/10 rounded-xl pl-10 pr-4 py-2 text-sm focus:outline-none focus:ring-1 focus:ring-primary text-slate-100 placeholder-slate-500"
          />
        </div>
        <div className="flex gap-2">
          <select 
            value={selectedType}
            onChange={(e) => setSelectedType(e.target.value)}
            className="px-4 py-2 bg-white/5 border border-white/10 rounded-xl text-sm hover:bg-white/10 text-slate-100 focus:outline-none focus:ring-1 focus:ring-primary"
          >
            <option value="">All Types</option>
            {reportTypeOptions.map((t) => (
              <option key={t} value={t}>{t}</option>
            ))}
          </select>
          <button
            onClick={() => { void loadReports(true); }}
            className="px-4 py-2 bg-white/5 border border-white/10 rounded-xl text-sm flex items-center gap-2 hover:bg-white/10 text-slate-300"
          >
            <RefreshCw size={14} /> Refresh
          </button>
          <button className="px-4 py-2 bg-white/5 border border-white/10 rounded-xl text-sm flex items-center gap-2 hover:bg-white/10 text-slate-300">
            <Calendar size={14} /> Date Range
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-5 gap-4">
        <div className="lg:col-span-2 grid grid-cols-1 gap-4">
        {isLoadingReports ? (
          <div className="p-12 rounded-2xl bg-white/5 border border-white/10 text-center text-slate-400">Loading reports...</div>
        ) : filteredReports.length === 0 ? (
          <div className="p-12 rounded-2xl bg-white/5 border border-white/10 text-center">
            <FileText size={32} className="mx-auto text-slate-600 mb-3" />
            <p className="text-slate-400">No reports found matching your search</p>
          </div>
        ) : (
          filteredReports.map((report) => (
            <div
              key={report.id}
              className={`p-6 rounded-2xl bg-white/5 border transition-all flex items-center justify-between group cursor-pointer ${selectedReportId === report.id ? 'border-primary/70' : 'border-white/10 hover:border-primary/50'}`}
              onClick={() => setSelectedReportId(report.id)}
            >
              <div className="flex items-center gap-6 flex-1">
                <div className="w-12 h-12 rounded-2xl bg-slate-800 flex items-center justify-center text-primary group-hover:scale-110 transition-transform">
                  <FileText size={24} />
                </div>
                <div className="flex-1">
                  <h3 className="font-bold text-lg text-slate-100">{report.title}</h3>
                  <div className="flex items-center gap-4 mt-1 text-sm text-slate-500">
                    <span>{new Date(report.created_at).toLocaleDateString()}</span>
                    <span className="w-1 h-1 rounded-full bg-slate-700"></span>
                    <span className="text-primary/80">{report.type}</span>
                    <span className="w-1 h-1 rounded-full bg-slate-700"></span>
                    <span>{report.status}</span>
                    {report.storage === 'supabase' ? (
                      <>
                        <span className="w-1 h-1 rounded-full bg-slate-700"></span>
                        <span className="text-cyan-300">Supabase</span>
                      </>
                    ) : null}
                  </div>
                  {report.prepared_by ? <p className="text-xs text-primary/80 mt-2">Prepared by {report.prepared_by}</p> : null}
                  <p className="text-sm text-slate-400 mt-1">{report.summary}</p>
                </div>
              </div>
              <div className="flex items-center gap-3">
                <button 
                  onClick={(e) => {
                    e.stopPropagation();
                    void handleQuickDownload(report.id);
                  }}
                  className="p-2.5 rounded-xl bg-white/5 hover:bg-white/10 text-slate-300 border border-white/10 transition-colors"
                  title="Download PDF"
                >
                  <Download size={18} />
                </button>
                <button
                  onClick={(e) => {
                    e.stopPropagation();
                    setSelectedReportId(report.id);
                  }}
                  className="text-xs font-bold text-primary hover:underline px-4 py-2 flex items-center gap-1"
                >
                  <Eye size={14} /> View
                </button>
              </div>
            </div>
          ))
        )}
        </div>

        <div className="lg:col-span-3 p-6 rounded-2xl bg-white/5 border border-white/10">
          {isLoadingDetail ? (
            <div className="text-slate-400">Loading detailed report...</div>
          ) : !selectedReport ? (
            <div className="text-slate-400">Select a report to view full details.</div>
          ) : (
            <div className="space-y-5">
              <div className="flex items-start justify-between gap-4">
                <div>
                  <h3 className="font-bold text-2xl text-slate-100">{selectedReport.title}</h3>
                  <p className="text-sm text-slate-400 mt-1">Prepared by {selectedReport.prepared_by || 'Business Analyst'} · {new Date(selectedReport.generated_at).toLocaleString()}</p>
                </div>
                <button
                  onClick={() => handleDownloadPdf(selectedReport)}
                  className="px-3 py-2 rounded-lg bg-primary hover:bg-primary/80 text-white text-sm flex items-center gap-2"
                >
                  <Download size={14} /> Export PDF
                </button>
              </div>

              <div className="p-4 rounded-xl bg-slate-950/50 border border-white/10">
                <h4 className="text-sm font-semibold text-slate-200 mb-2">Executive Summary</h4>
                <p className="text-sm text-slate-300 leading-relaxed">{selectedReport.executive_summary}</p>
              </div>

              {selectedReport.sections.map((section, idx) => (
                <div key={`${section.heading}-${idx}`} className="p-4 rounded-xl bg-white/5 border border-white/10">
                  <h4 className="font-semibold text-slate-200 mb-2">{section.heading}</h4>
                  <ul className="space-y-1 text-sm text-slate-300">
                    {section.items.map((item, i) => (
                      <li key={i}>- {item}</li>
                    ))}
                  </ul>
                </div>
              ))}

              {selectedReport.tables && Object.entries(selectedReport.tables).map(([tableName, rows]) => (
                rows && rows.length > 0 ? (
                  <div key={tableName} className="p-4 rounded-xl bg-white/5 border border-white/10 overflow-x-auto">
                    <h4 className="font-semibold text-slate-200 mb-2 capitalize">{tableName.replace(/_/g, ' ')}</h4>
                    <table className="w-full text-left text-xs text-slate-300">
                      <thead>
                        <tr>
                          {Object.keys(rows[0]).map((header) => (
                            <th key={header} className="pb-2 pr-3 font-semibold text-slate-400">{header}</th>
                          ))}
                        </tr>
                      </thead>
                      <tbody>
                        {rows.slice(0, 12).map((row, rowIndex) => (
                          <tr key={`${tableName}-${rowIndex}`} className="border-t border-white/10">
                            {Object.keys(rows[0]).map((header) => (
                              <td key={`${tableName}-${rowIndex}-${header}`} className="py-2 pr-3">
                                {String(row[header] ?? '')}
                              </td>
                            ))}
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                ) : null
              ))}

              <div className="p-4 rounded-xl bg-white/5 border border-white/10">
                <h4 className="font-semibold text-slate-200 mb-2">Recommendations</h4>
                <ul className="space-y-1 text-sm text-slate-300">
                  {selectedReport.recommendations.map((item, idx) => (
                    <li key={idx}>{idx + 1}. {item}</li>
                  ))}
                </ul>
              </div>
            </div>
          )}
        </div>
      </div>

      <div className="p-12 rounded-3xl bg-gradient-to-br from-primary/10 via-background to-accent/10 border border-white/10 flex flex-col items-center text-center">
        <div className="w-20 h-20 rounded-full bg-white/5 flex items-center justify-center mb-6">
          <Bot size={40} className="text-primary" />
        </div>
        <h3 className="text-2xl font-bold">Schedule an Automatic Sync</h3>
        <p className="text-slate-400 mt-2 max-w-md mx-auto">
          Set up daily or weekly automated reports delivered with dataset-backed KPIs and forecast diagnostics.
        </p>
        <button
          onClick={() => {
            void openAutoReportsModal();
          }}
          className="mt-6 px-6 py-2.5 bg-primary hover:bg-primary/80 text-white rounded-xl font-semibold transition-colors"
        >
          Configure Auto-Reports
        </button>
      </div>

      {autoReportsOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/65 p-4">
          <div className="w-full max-w-5xl rounded-2xl border border-white/10 bg-slate-950 p-6">
            <div className="mb-4 flex items-center justify-between">
              <div>
                <h4 className="text-xl font-bold text-slate-100">Auto-Reports Scheduler</h4>
                <p className="text-sm text-slate-400">Daily or weekly report sync with KPI and forecast diagnostics.</p>
              </div>
              <button
                onClick={() => setAutoReportsOpen(false)}
                className="rounded-lg border border-white/10 p-2 text-slate-400 hover:bg-white/5 hover:text-white"
              >
                <X size={16} />
              </button>
            </div>

            {autoReportsNotice ? (
              <div className="mb-4 rounded-lg border border-cyan-500/40 bg-cyan-500/10 px-3 py-2 text-sm text-cyan-300">
                {autoReportsNotice}
              </div>
            ) : null}

            {isLoadingAutoReports ? (
              <div className="py-12 text-center text-slate-400">Loading scheduler settings...</div>
            ) : (
              <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
                <div className="space-y-4 rounded-xl border border-white/10 bg-white/5 p-4">
                  <div className="flex items-center justify-between">
                    <label className="text-sm font-semibold text-slate-200">Enable Automatic Sync</label>
                    <input
                      type="checkbox"
                      checked={autoReportsConfig.enabled}
                      onChange={(e) =>
                        setAutoReportsConfig((prev) => ({
                          ...prev,
                          enabled: e.target.checked,
                        }))
                      }
                      className="h-4 w-4"
                    />
                  </div>

                  <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
                    <div>
                      <label className="mb-1 block text-xs text-slate-400">Frequency</label>
                      <select
                        value={autoReportsConfig.frequency}
                        onChange={(e) =>
                          setAutoReportsConfig((prev) => ({
                            ...prev,
                            frequency: e.target.value as 'daily' | 'weekly',
                          }))
                        }
                        className="w-full rounded-lg border border-white/10 bg-slate-900 px-3 py-2 text-sm text-slate-100"
                      >
                        <option value="daily">Daily</option>
                        <option value="weekly">Weekly</option>
                      </select>
                    </div>

                    <div>
                      <label className="mb-1 block text-xs text-slate-400">UTC Time</label>
                      <input
                        type="time"
                        value={autoReportsConfig.time_utc}
                        onChange={(e) =>
                          setAutoReportsConfig((prev) => ({
                            ...prev,
                            time_utc: e.target.value,
                          }))
                        }
                        className="w-full rounded-lg border border-white/10 bg-slate-900 px-3 py-2 text-sm text-slate-100"
                      />
                    </div>
                  </div>

                  {autoReportsConfig.frequency === 'weekly' ? (
                    <div>
                      <label className="mb-1 block text-xs text-slate-400">Weekly Run Day</label>
                      <select
                        value={autoReportsConfig.weekday}
                        onChange={(e) =>
                          setAutoReportsConfig((prev) => ({
                            ...prev,
                            weekday: Number(e.target.value),
                          }))
                        }
                        className="w-full rounded-lg border border-white/10 bg-slate-900 px-3 py-2 text-sm text-slate-100"
                      >
                        {WEEKDAY_OPTIONS.map((option) => (
                          <option key={option.value} value={option.value}>
                            {option.label}
                          </option>
                        ))}
                      </select>
                    </div>
                  ) : null}

                  <div>
                    <label className="mb-2 block text-xs text-slate-400">Report Bundles</label>
                    <div className="space-y-2">
                      {AUTO_REPORT_TYPE_OPTIONS.map((option) => (
                        <label key={option.id} className="flex cursor-pointer items-center gap-2 rounded-lg border border-white/10 bg-slate-900 px-3 py-2 text-sm text-slate-200">
                          <input
                            type="checkbox"
                            checked={autoReportsConfig.report_types.includes(option.id)}
                            onChange={() => toggleReportType(option.id)}
                            className="h-4 w-4"
                          />
                          {option.label}
                        </label>
                      ))}
                    </div>
                  </div>

                  <div>
                    <label className="mb-2 block text-xs text-slate-400">Recipients (one email per line)</label>
                    <textarea
                      value={autoReportsRecipientsText}
                      onChange={(e) => setAutoReportsRecipientsText(e.target.value)}
                      className="h-24 w-full rounded-lg border border-white/10 bg-slate-900 px-3 py-2 text-sm text-slate-100"
                      placeholder="ops@example.com"
                    />
                  </div>

                  <label className="flex items-center gap-2 text-sm text-slate-200">
                    <input
                      type="checkbox"
                      checked={autoReportsConfig.include_forecast_diagnostics}
                      onChange={(e) =>
                        setAutoReportsConfig((prev) => ({
                          ...prev,
                          include_forecast_diagnostics: e.target.checked,
                        }))
                      }
                      className="h-4 w-4"
                    />
                    Include forecast diagnostics snapshot
                  </label>

                  <div className="rounded-lg border border-white/10 bg-slate-900 p-3 text-xs text-slate-400">
                    <p>Scheduler status: {autoReportsConfig.scheduler_ready ? 'ready' : 'not ready'}</p>
                    <p>
                      Next run (UTC): {autoReportsConfig.next_run_utc ? new Date(autoReportsConfig.next_run_utc).toLocaleString() : 'not scheduled'}
                    </p>
                    {autoReportsConfig.scheduler_error ? (
                      <p className="mt-1 text-rose-300">Error: {autoReportsConfig.scheduler_error}</p>
                    ) : null}
                  </div>

                  <div className="flex flex-wrap gap-2 pt-1">
                    <button
                      onClick={() => {
                        void saveAutoReportsConfig();
                      }}
                      disabled={isSavingAutoReports}
                      className="rounded-lg bg-primary px-4 py-2 text-sm font-semibold text-white disabled:opacity-50"
                    >
                      {isSavingAutoReports ? 'Saving...' : 'Save Schedule'}
                    </button>
                    <button
                      onClick={() => {
                        void triggerAutoReportsNow();
                      }}
                      disabled={isTriggeringAutoReports}
                      className="flex items-center gap-2 rounded-lg border border-cyan-500/40 bg-cyan-500/10 px-4 py-2 text-sm font-semibold text-cyan-200 disabled:opacity-50"
                    >
                      {isTriggeringAutoReports ? <Loader size={14} className="animate-spin" /> : <Play size={14} />} Run Now
                    </button>
                    <button
                      onClick={() => {
                        void loadAutoReportsData();
                      }}
                      className="flex items-center gap-2 rounded-lg border border-white/10 bg-white/5 px-4 py-2 text-sm text-slate-300"
                    >
                      <Settings size={14} /> Refresh
                    </button>
                  </div>
                </div>

                <div className="rounded-xl border border-white/10 bg-white/5 p-4">
                  <h5 className="mb-3 text-sm font-semibold text-slate-200">Recent Auto-Report Runs</h5>
                  {autoReportsRuns.length === 0 ? (
                    <p className="text-sm text-slate-400">No auto-report runs yet.</p>
                  ) : (
                    <div className="max-h-[470px] space-y-2 overflow-y-auto pr-1">
                      {autoReportsRuns.map((run) => (
                        <div key={run.run_id} className="rounded-lg border border-white/10 bg-slate-900 p-3 text-sm">
                          <div className="flex items-center justify-between gap-2">
                            <p className="font-medium text-slate-200">{run.run_id}</p>
                            <span className={`rounded-full px-2 py-0.5 text-[11px] ${run.status === 'completed' ? 'bg-emerald-500/20 text-emerald-300' : 'bg-rose-500/20 text-rose-300'}`}>
                              {run.status}
                            </span>
                          </div>
                          <p className="mt-1 text-xs text-slate-400">
                            {new Date(run.started_at).toLocaleString()} • trigger: {run.trigger}
                          </p>
                          <p className="mt-1 text-xs text-slate-400">Reports: {run.report_count ?? 0}</p>
                          <p className="mt-1 text-xs text-slate-500">
                            Recipients: {(run.recipients || []).length > 0 ? run.recipients?.join(', ') : 'none'}
                          </p>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
