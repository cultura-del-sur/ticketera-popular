"use client";

import { useEffect, useRef, useState } from "react";
import { cropImage } from "@ui-sdk/react/image";
import {
  ImageCropper, ImageCropperHandle, ImageCropperImage, ImageCropperSelection,
  ImageCropperViewport, type ImageCrop,
} from "@ui-sdk/react/image-cropper";
import { Button } from "@/components/ui/button";

export async function cropEventImage(file: File, crop: ImageCrop): Promise<File> {
  const type = ["image/jpeg", "image/png", "image/webp"].includes(file.type) ? file.type : "image/png";
  return cropImage(file, crop, { type, quality: 0.9 });
}

export function EventImageCropper({ file, url, onCropped, onCancel }: {
  file: File; url: string; onCropped: (cropped: File) => void; onCancel: () => void;
}) {
  const [crop, setCrop] = useState<ImageCrop>();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function apply() {
    if (!crop) return;
    setBusy(true);
    setError("");
    try {
      const cropped = await cropEventImage(file, crop);
      if (cropped.size > 1024 * 1024) {
        setError("El recorte supera 1 MB. Elegí una zona más pequeña.");
        return;
      }
      onCropped(cropped);
    } catch {
      setError("No pudimos recortar esta imagen. Probá con otro archivo.");
    } finally {
      setBusy(false);
    }
  }

  return <div className="workspace-crop-editor">
    <p className="workspace-crop-help">Mové el marco y arrastrá sus esquinas. Con teclado, usá las flechas sobre el marco o sus esquinas.</p>
    <ImageCropper aria-label="Recorte de la imagen del evento" src={url} onCropChange={setCrop} disabled={busy}>
      <ImageCropperViewport className="workspace-crop-viewport">
        <ImageCropperImage alt="Imagen original para recortar" />
        <ImageCropperSelection aria-label="Mover el marco de recorte" />
        <ImageCropperHandle position="nw" aria-label="Ajustar esquina superior izquierda" />
        <ImageCropperHandle position="ne" aria-label="Ajustar esquina superior derecha" />
        <ImageCropperHandle position="sw" aria-label="Ajustar esquina inferior izquierda" />
        <ImageCropperHandle position="se" aria-label="Ajustar esquina inferior derecha" />
      </ImageCropperViewport>
    </ImageCropper>
    {error && <p role="alert" className="text-sm text-destructive">{error}</p>}
    <div className="workspace-image-actions"><Button type="button" disabled={busy || !crop} onClick={apply}>{busy ? "Recortando…" : "Aplicar recorte"}</Button><Button type="button" variant="outline" disabled={busy} onClick={onCancel}>Cancelar</Button></div>
  </div>;
}

export function EventImageCropDialog({ file, url, onCropped, onCancel }: {
  file: File; url: string; onCropped: (cropped: File) => void; onCancel: () => void;
}) {
  const dialog = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    dialog.current?.showModal();
    return () => { if (dialog.current?.open) dialog.current.close(); };
  }, []);

  return <dialog ref={dialog} className="workspace-crop-dialog" aria-labelledby="event-crop-dialog-title"
    onCancel={(event) => { event.preventDefault(); onCancel(); }}>
    <h2 id="event-crop-dialog-title">Recortar imagen</h2>
    <EventImageCropper file={file} url={url} onCropped={onCropped} onCancel={onCancel} />
  </dialog>;
}
