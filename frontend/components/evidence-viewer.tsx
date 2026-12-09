"use client";
import { useEffect, useRef } from "react";
import { X, ExternalLink } from "lucide-react";
import { Button } from "@/components/ui/button";
import type { Document, Evidence } from "@/lib/contracts";
import { dateLabel } from "@/lib/utils";
export function EvidenceViewer({
  card,
  documents,
  onClose,
}: {
  card: Evidence | null;
  documents: Document[];
  onClose: () => void;
}) {
  const dialog = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    if (card) dialog.current?.showModal();
    else dialog.current?.close();
  }, [card]);
  const doc = documents.find((d) => d.id === card?.document_id);
  return (
    <dialog
      ref={dialog}
      onCancel={onClose}
      onClose={onClose}
      aria-labelledby="source-title"
    >
      <div className="dialog-header">
        <span className="badge success">Exact span verified</span>
        <Button variant="ghost" onClick={onClose} aria-label="Close source">
          <X size={20} aria-hidden="true" />
        </Button>
      </div>
      {card && doc ? (
        <>
          <h2 id="source-title">{doc.title}</h2>
          <p className="muted">
            {doc.publisher} · {dateLabel(doc.published_at)}
          </p>
          <p className="source-text">
            {doc.text.slice(0, card.start)}
            <mark>{doc.text.slice(card.start, card.end)}</mark>
            {doc.text.slice(card.end)}
          </p>
          <p className="small">
            Evidence ID: {card.id}
            <br />
            Characters {card.start}–{card.end}. Quotation accuracy does not
            establish that a source is truthful.
          </p>
          {doc.synthetic ? (
            <p className="notice">
              Synthetic fixture. This is not a real company filing.
            </p>
          ) : (
            <a
              className="text-link"
              href={doc.url}
              target="_blank"
              rel="noopener noreferrer"
            >
              Open original source <ExternalLink size={15} aria-hidden="true" />
            </a>
          )}
        </>
      ) : (
        <p id="source-title">Source is unavailable.</p>
      )}
    </dialog>
  );
}
