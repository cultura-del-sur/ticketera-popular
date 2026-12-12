import { PublicEventImage } from "@/components/public-event-image";

export function PublicArtwork({ title, image, compact = false }: {
  title: string;
  image?: { url: string; alt: string };
  compact?: boolean;
}) {
  return <div className={compact ? "public-event-row-image" : "public-artwork"}>
    {image ? <PublicEventImage key={image.url} url={image.url} alt={image.alt} /> :
      <div className="public-artwork-fallback" aria-hidden="true">
        <small>Ticketera Popular presenta</small>
        <strong>{title}</strong>
        <span>Cultura que nos encuentra</span>
      </div>}
  </div>;
}
