"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import { FilePond, registerPlugin } from "react-filepond";
import type { FilePondFile } from "filepond";
import FilePondPluginFileValidateType from "filepond-plugin-file-validate-type";
import FilePondPluginFileValidateSize from "filepond-plugin-file-validate-size";
import FilePondPluginImagePreview from "filepond-plugin-image-preview";
import FilePondPluginImageEdit from "filepond-plugin-image-edit";
import { useRouter } from "next/navigation";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { EventImage } from "./event-image";
import { EventImageCropDialog } from "./event-image-cropper";
import { deleteEventImage, updateEventImageAlt, uploadEventImage } from "./event-image-actions";

const MAX_IMAGE_BYTES = 1024 * 1024;
const IMAGE_TYPES = ["image/jpeg", "image/png", "image/webp"];
registerPlugin(FilePondPluginFileValidateType, FilePondPluginFileValidateSize, FilePondPluginImagePreview, FilePondPluginImageEdit);

type PondImageEditor = {
  open: (file: File, instructions: unknown) => void;
  onconfirm?: (output: { data: Record<string, unknown> }) => void;
  oncancel?: () => void;
  onclose?: () => void;
};

export function EventImageForm({ venueId, eventId, image }: {
  venueId: string; eventId: string; image: { url: string; alt: string; version: string } | null;
}) {
  const router = useRouter();
  const sourceObjectUrl = useRef<string | null>(null);
  const [sourceFile, setSourceFile] = useState<File | null>(null);
  const [sourceUrl, setSourceUrl] = useState<string | null>(null);
  const [file, setFile] = useState<File | null>(null);
  const [savedImage, setSavedImage] = useState(image);
  const [cropOpen, setCropOpen] = useState(false);
  const [alt, setAlt] = useState("");
  const [savedAlt, setSavedAlt] = useState(image?.alt ?? "");
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState("");
  const [fields, setFields] = useState<Record<string, string>>({});
  const [savedAltError, setSavedAltError] = useState("");
  const imageEditor = useMemo<PondImageEditor>(() => ({ open: () => setCropOpen(true) }), []);

  useEffect(() => () => { if (sourceObjectUrl.current) URL.revokeObjectURL(sourceObjectUrl.current); }, []);
  useEffect(() => { setSavedImage(image); setSavedAlt(image?.alt ?? ""); }, [image]);

  function clearPreview() {
    if (sourceObjectUrl.current) URL.revokeObjectURL(sourceObjectUrl.current);
    sourceObjectUrl.current = null;
    setSourceFile(null);
    setSourceUrl(null);
    setCropOpen(false);
  }

  function selectFile(candidate: File | null) {
    clearPreview();
    setMessage("");
    setFields({});
    if (!candidate) { setFile(null); setAlt(""); return; }
    setFile(candidate);
    setSourceFile(candidate);
    setAlt("");
    const url = URL.createObjectURL(candidate);
    sourceObjectUrl.current = url;
    setSourceUrl(url);
  }

  function useCroppedFile(cropped: File) {
    if (sourceObjectUrl.current) URL.revokeObjectURL(sourceObjectUrl.current);
    const url = URL.createObjectURL(cropped);
    sourceObjectUrl.current = url;
    setSourceFile(cropped);
    setSourceUrl(url);
    setFile(cropped);
    setCropOpen(false);
    setMessage("");
    setFields({});
    imageEditor.onconfirm?.({ data: {} });
    imageEditor.onclose?.();
  }

  function cancelCrop() {
    setCropOpen(false);
    imageEditor.oncancel?.();
    imageEditor.onclose?.();
  }

  function rejectFile(item?: FilePondFile) {
    const candidate = item?.file;
    const message = candidate && candidate.size > MAX_IMAGE_BYTES ? "Subí una imagen de hasta 1 MB."
      : candidate && !IMAGE_TYPES.includes(candidate.type) ? "Subí un JPEG, PNG o WebP válido."
      : "No pudimos seleccionar esa imagen. Elegí un JPEG, PNG o WebP de hasta 1 MB.";
    selectFile(null);
    setMessage("");
    setFields({ image: message });
  }

  function updatePond(files: FilePondFile[]) {
    const selected = files[0]?.file ?? null;
    if (selected === sourceFile && (selected !== null || file === null)) return;
    selectFile(selected ? selected instanceof File ? selected : new File([selected], selected.name, { type: selected.type, lastModified: selected.lastModified }) : null);
  }

  function removePondFile(removed: FilePondFile) {
    if (removed.file === sourceFile) selectFile(null);
  }

  async function upload(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setMessage(""); setFields({});
    if (!file) { setFields({ image: "Elegí una imagen." }); return; }
    if (file.size > MAX_IMAGE_BYTES) { setFields({ image: "Subí una imagen de hasta 1 MB." }); return; }
    setSaving(true);
    try {
      const result = await uploadEventImage(venueId, eventId, file, alt.trim());
      if (!result.ok) { setMessage(result.message); setFields(result.fields ?? {}); return; }
      clearPreview();
      setFile(null);
      setAlt("");
      setSavedImage(result.image);
      setSavedAlt(result.image?.alt ?? "");
      setSavedAltError("");
      router.refresh();
    } catch {
      setMessage("No pudimos actualizar la imagen. Reintentá.");
    } finally { setSaving(false); }
  }

  async function remove() {
    setSaving(true); setMessage(""); setFields({});
    try {
      const result = await deleteEventImage(venueId, eventId);
      if (!result.ok) { setMessage(result.message); return; }
      clearPreview();
      setFile(null);
      setAlt("");
      setSavedImage(null);
      setSavedAlt("");
      setSavedAltError("");
      router.refresh();
    } catch {
      setMessage("No pudimos eliminar la imagen. Reintentá.");
    } finally { setSaving(false); }
  }

  async function saveAlt(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSaving(true); setMessage(""); setSavedAltError("");
    try {
      const result = await updateEventImageAlt(venueId, eventId, savedAlt.trim(), savedImage!.version);
      if (!result.ok) { setMessage(result.message); setSavedAltError(result.fields?.image_alt ?? result.fields?.image_version ?? ""); return; }
      setSavedImage(result.image);
      router.refresh();
    } catch {
      setMessage("No pudimos actualizar la descripción. Reintentá.");
    } finally { setSaving(false); }
  }

  return <section className="workspace-editor-panel" aria-labelledby="editor-image-title">
    <div className="workspace-editor-panel-heading"><span>02</span><div><p className="workspace-eyebrow">IMAGEN DEL EVENTO</p><h2 id="editor-image-title">Una imagen para la cartelera</h2><p>JPEG, PNG o WebP de hasta 1 MB y 4096 × 4096 píxeles, con texto alternativo.</p></div></div>
    <div className="workspace-editor-fields">
      {message && <Alert>{message}</Alert>}
      {savedImage && <figure className="workspace-image-saved">
        <EventImage key={savedImage.url} url={savedImage.url} alt={savedImage.alt} />
        <button type="button" className="workspace-image-remove filepond--file-action-button" aria-label="Quitar imagen" title="Quitar imagen" disabled={saving} onClick={remove}>
          <svg width="26" height="26" viewBox="0 0 26 26" aria-hidden="true"><path d="M11.586 13l-2.293 2.293a1 1 0 0 0 1.414 1.414L13 14.414l2.293 2.293a1 1 0 0 0 1.414-1.414L14.414 13l2.293-2.293a1 1 0 0 0-1.414-1.414L13 11.586l-2.293-2.293a1 1 0 0 0-1.414 1.414L11.586 13z" fill="currentColor" fillRule="nonzero" /></svg>
        </button>
        <figcaption>{savedImage.alt}</figcaption>
      </figure>}
      {savedImage && <form onSubmit={saveAlt} className="workspace-image-form">
        <label className="block workspace-image-alt-label">Texto alternativo<input required maxLength={250} value={savedAlt} onChange={(event) => setSavedAlt(event.target.value)} className="mt-1 block w-full rounded-md border px-3 py-2" aria-invalid={Boolean(savedAltError)} />{savedAltError && <span role="alert" className="block text-sm text-destructive">{savedAltError}</span>}</label>
        <div className="workspace-image-actions"><Button type="submit" disabled={saving || savedAlt.trim() === savedImage.alt}>{saving ? "Guardando…" : "Guardar descripción"}</Button></div>
      </form>}
      <form onSubmit={upload} className="workspace-image-form">
        <div>
          <FilePond className="workspace-image-pond" files={sourceFile ? [sourceFile] : []}
            onupdatefiles={updatePond} onremovefile={(_, item) => removePondFile(item)}
            onwarning={(_, item) => rejectFile(item)} onerror={(_, item) => rejectFile(item)}
            allowMultiple={false} maxFiles={1} allowReplace disabled={saving} credits={false}
            acceptedFileTypes={IMAGE_TYPES} maxFileSize={String(MAX_IMAGE_BYTES)} dropValidation
            instantUpload={false} allowProcess={false} server={null}
            {...{ imageEditEditor: imageEditor, imageEditInstantEdit: false, imagePreviewMaxHeight: 160 }}
            labelIdle={'<span class="workspace-image-drop-copy">Arrastrá una imagen acá</span><span class="filepond--label-action">Elegir archivo</span>'}
            labelFileAdded="Imagen lista para guardar" labelFileRemoved="Imagen quitada"
            labelFileTypeNotAllowed="Formato no admitido" fileValidateTypeLabelExpectedTypes="JPEG, PNG o WebP"
            labelMaxFileSizeExceeded="La imagen supera 1 MB" labelMaxFileSize="El tamaño máximo es 1 MB" />
          {fields.image && <span id="event-image-file-error" role="alert" className="block text-sm text-destructive">{fields.image}</span>}
        </div>
        {file && <label className="block workspace-image-alt-label">Texto alternativo<input required maxLength={250} value={alt} onChange={(event) => setAlt(event.target.value)} className="mt-1 block w-full rounded-md border px-3 py-2" aria-invalid={Boolean(fields.image_alt)} />{fields.image_alt && <span role="alert" className="block text-sm text-destructive">{fields.image_alt}</span>}</label>}
        <div className="workspace-image-actions">
          <Button type="submit" disabled={saving || !file}>{saving ? "Guardando…" : savedImage ? "Reemplazar imagen" : "Guardar imagen"}</Button>
        </div>
      </form>
      {cropOpen && sourceFile && sourceUrl && <EventImageCropDialog file={sourceFile} url={sourceUrl} onCropped={useCroppedFile} onCancel={cancelCrop} />}
    </div>
  </section>;
}
