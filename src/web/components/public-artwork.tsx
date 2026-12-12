import { PublicEventImage } from "@/components/public-event-image";

export function PublicArtwork({ title, image, variant = "hero" }: {
  title: string;
  image?: { url: string; alt: string };
  variant?: "hero" | "card";
}) {
  return <div className={variant === "card" ? "public-event-card-image" : "public-artwork"}>
    {image ? <PublicEventImage key={image.url} url={image.url} alt={image.alt} /> :
      <div className="public-artwork-fallback" aria-hidden="true">
        <small>Ticketera Popular presenta</small>
        <strong>{title}</strong>
        <span>Cultura que nos encuentra</span>
      </div>}
  </div>;
}
