"use client";

import { useState, useEffect, useCallback, useRef } from "react";
import {
  X,
  Table2,
  ChevronLeft,
  ChevronRight,
  Download,
  Save,
  Undo2,
  Search,
} from "lucide-react";

interface DataPreviewModalProps {
  onClose: () => void;
}

interface PreviewData {
  columns: string[];
  shape: [number, number];
  head: Record<string, unknown>[];
  dtypes: Record<string, string>;
}

export function DataPreviewModal({ onClose }: DataPreviewModalProps) {
  const [data, setData] = useState<PreviewData | null>(null);
  const [editedRows, setEditedRows] = useState<
    Record<string, Record<string, string>>
  >({});
  const [loading, setLoading] = useState(false);
  const [page, setPage] = useState(0);
  const [searchTerm, setSearchTerm] = useState("");
  const [editingCell, setEditingCell] = useState<{
    row: number;
    col: string;
  } | null>(null);
  const inputRef = useRef<HTMLInputElement>(null);
  const pageSize = 25;

  const fetchPreview = useCallback(async () => {
    setLoading(true);
    try {
      const res = await fetch(`/api/data/preview?rows=200`);
      if (res.ok) {
        const json = await res.json();
        setData(json);
      }
    } catch {
      /* ignore */
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchPreview();
    setPage(0);
  }, [fetchPreview]);

  // Focus input when editing a cell
  useEffect(() => {
    if (editingCell && inputRef.current) {
      inputRef.current.focus();
      inputRef.current.select();
    }
  }, [editingCell]);

  const rows = data?.head ?? [];
  const columns = data?.columns ?? [];

  // Filter rows by search term
  const filteredRows = searchTerm
    ? rows.filter((row) =>
        columns.some((col) =>
          String(row[col] ?? "")
            .toLowerCase()
            .includes(searchTerm.toLowerCase())
        )
      )
    : rows;

  const totalPages = Math.max(1, Math.ceil(filteredRows.length / pageSize));
  const pagedRows = filteredRows.slice(page * pageSize, (page + 1) * pageSize);

  const getCellValue = (rowIdx: number, col: string): string => {
    const key = `${rowIdx}-${col}`;
    if (editedRows[`${rowIdx}`]?.[col] !== undefined) {
      return editedRows[`${rowIdx}`][col];
    }
    return String(rows[rowIdx]?.[col] ?? "");
  };

  const setCellValue = (rowIdx: number, col: string, value: string) => {
    setEditedRows((prev) => ({
      ...prev,
      [`${rowIdx}`]: {
        ...(prev[`${rowIdx}`] || {}),
        [col]: value,
      },
    }));
  };

  const hasEdits = Object.keys(editedRows).length > 0;

  const undoAllEdits = () => {
    setEditedRows({});
    setEditingCell(null);
  };

  const handleDownloadCSV = () => {
    if (!data || !rows.length) return;
    const header = columns.join(",");
    const csvRows = rows.map((row, i) =>
      columns
        .map((col) => {
          const val =
            editedRows[`${i}`]?.[col] ?? String(row[col] ?? "");
          return `"${val.replace(/"/g, '""')}"`;
        })
        .join(",")
    );
    const csv = [header, ...csvRows].join("\n");
    const blob = new Blob([csv], { type: "text/csv" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "sales_data.csv";
    a.click();
    URL.revokeObjectURL(url);
  };

  const editCount = Object.values(editedRows).reduce(
    (sum, row) => sum + Object.keys(row).length,
    0
  );

  return (
    <div className="fixed inset-0 z-[100] flex items-center justify-center">
      {/* Backdrop */}
      <div
        className="absolute inset-0 bg-black/60 backdrop-blur-sm"
        onClick={onClose}
      />

      {/* Modal */}
      <div className="relative w-[92vw] max-w-7xl max-h-[88vh] glass-card flex flex-col overflow-hidden">
        {/* Header */}
        <div className="flex items-center justify-between px-6 py-4 border-b border-white/10">
          <div className="flex items-center gap-3">
            <Table2 className="w-5 h-5 text-blue-400" />
            <div>
              <h2 className="text-sm font-semibold" style={{ color: "var(--text-primary)" }}>
                Data Editor
              </h2>
              {data && (
                <p className="text-[11px]" style={{ color: "var(--text-muted)" }}>
                  {data.shape[0].toLocaleString()} rows &times; {data.shape[1]}{" "}
                  columns
                  {editCount > 0 && (
                    <span className="ml-2 text-amber-400">
                      ({editCount} edit{editCount !== 1 ? "s" : ""})
                    </span>
                  )}
                </p>
              )}
            </div>
          </div>

          <div className="flex items-center gap-2">
            {/* Search */}
            <div className="relative">
              <Search className="w-3 h-3 absolute left-2.5 top-1/2 -translate-y-1/2" style={{ color: "var(--text-muted)" }} />
              <input
                type="text"
                value={searchTerm}
                onChange={(e) => {
                  setSearchTerm(e.target.value);
                  setPage(0);
                }}
                placeholder="Search..."
                className="glass-input pl-7 pr-3 py-1.5 text-xs w-40"
              />
            </div>

            {hasEdits && (
              <button
                onClick={undoAllEdits}
                className="btn-secondary text-xs flex items-center gap-1.5 text-amber-400"
                title="Undo all edits"
              >
                <Undo2 className="w-3 h-3" /> Undo
              </button>
            )}
            <button
              onClick={handleDownloadCSV}
              className="btn-secondary text-xs flex items-center gap-1.5"
            >
              <Download className="w-3 h-3" />{" "}
              {hasEdits ? "Export (with edits)" : "Export CSV"}
            </button>
            <button
              onClick={onClose}
              className="p-1.5 rounded-lg hover:bg-white/10 transition"
              style={{ color: "var(--text-secondary)" }}
            >
              <X className="w-4 h-4" />
            </button>
          </div>
        </div>

        {/* Table */}
        <div className="flex-1 overflow-auto px-2 py-2">
          {loading ? (
            <div className="flex items-center justify-center h-40">
              <div className="spinner mr-3" />
              <span className="text-sm" style={{ color: "var(--text-muted)" }}>
                Loading data...
              </span>
            </div>
          ) : (
            <table className="w-full text-xs border-collapse">
              <thead>
                <tr>
                  <th
                    className="text-left px-3 py-2 font-semibold border-b sticky top-0 backdrop-blur-md whitespace-nowrap z-10"
                    style={{
                      color: "var(--text-muted)",
                      borderColor: "var(--glass-border)",
                      background: "var(--bg-primary)",
                    }}
                  >
                    #
                  </th>
                  {columns.map((col) => (
                    <th
                      key={col}
                      className="text-left px-3 py-2 font-semibold border-b sticky top-0 backdrop-blur-md whitespace-nowrap z-10"
                      style={{
                        color: "var(--text-muted)",
                        borderColor: "var(--glass-border)",
                        background: "var(--bg-primary)",
                      }}
                    >
                      {col}
                      {data?.dtypes[col] && (
                        <span
                          className="ml-1 text-[9px] font-normal"
                          style={{ color: "var(--text-muted)", opacity: 0.6 }}
                        >
                          ({data.dtypes[col]})
                        </span>
                      )}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {pagedRows.map((row, i) => {
                  const absIdx = (searchTerm ? rows.indexOf(row) : page * pageSize + i);
                  return (
                    <tr key={i} className="hover:bg-white/[0.03] transition-colors">
                      <td
                        className="px-3 py-1.5 border-b"
                        style={{
                          color: "var(--text-muted)",
                          borderColor: "rgba(128,128,128,0.1)",
                        }}
                      >
                        {absIdx + 1}
                      </td>
                      {columns.map((col) => {
                        const isEditing =
                          editingCell?.row === absIdx && editingCell?.col === col;
                        const isEdited =
                          editedRows[`${absIdx}`]?.[col] !== undefined;
                        const value = getCellValue(absIdx, col);

                        return (
                          <td
                            key={col}
                            className={`px-3 py-1.5 border-b whitespace-nowrap max-w-[220px] cursor-pointer ${
                              isEdited ? "bg-amber-500/10" : ""
                            }`}
                            style={{
                              color: "var(--text-primary)",
                              borderColor: "rgba(128,128,128,0.1)",
                            }}
                            onDoubleClick={() =>
                              setEditingCell({ row: absIdx, col })
                            }
                          >
                            {isEditing ? (
                              <input
                                ref={inputRef}
                                type="text"
                                defaultValue={value}
                                className="w-full bg-blue-500/10 border border-blue-500/30 rounded px-1.5 py-0.5 text-xs outline-none focus:border-blue-400"
                                style={{ color: "var(--text-primary)" }}
                                onBlur={(e) => {
                                  if (
                                    e.target.value !==
                                    String(rows[absIdx]?.[col] ?? "")
                                  ) {
                                    setCellValue(absIdx, col, e.target.value);
                                  }
                                  setEditingCell(null);
                                }}
                                onKeyDown={(e) => {
                                  if (e.key === "Enter") {
                                    (e.target as HTMLInputElement).blur();
                                  }
                                  if (e.key === "Escape") {
                                    setEditingCell(null);
                                  }
                                }}
                              />
                            ) : (
                              <span className="truncate block">{value}</span>
                            )}
                          </td>
                        );
                      })}
                    </tr>
                  );
                })}
              </tbody>
            </table>
          )}
        </div>

        {/* Footer — pagination + hint */}
        <div className="flex items-center justify-between px-6 py-3 border-t" style={{ borderColor: "var(--glass-border)" }}>
          <div className="flex items-center gap-4">
            <span className="text-[11px]" style={{ color: "var(--text-muted)" }}>
              {searchTerm
                ? `${filteredRows.length} matches — `
                : ""}
              Page {page + 1} of {totalPages}
            </span>
            <span className="text-[10px]" style={{ color: "var(--text-muted)", opacity: 0.6 }}>
              Double-click a cell to edit
            </span>
          </div>
          <div className="flex items-center gap-1">
            <button
              onClick={() => setPage((p) => Math.max(0, p - 1))}
              disabled={page === 0}
              className="p-1.5 rounded-lg hover:bg-white/10 disabled:opacity-30 transition"
              style={{ color: "var(--text-secondary)" }}
            >
              <ChevronLeft className="w-4 h-4" />
            </button>
            <button
              onClick={() => setPage((p) => Math.min(totalPages - 1, p + 1))}
              disabled={page >= totalPages - 1}
              className="p-1.5 rounded-lg hover:bg-white/10 disabled:opacity-30 transition"
              style={{ color: "var(--text-secondary)" }}
            >
              <ChevronRight className="w-4 h-4" />
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
