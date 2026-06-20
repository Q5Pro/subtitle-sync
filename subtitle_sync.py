"""
Subtitle Sync
==============
.srt altyazı dosyalarının zamanlamasını kaydırır, hızını ayarlar veya
iki video/altyazı arasındaki senkronizasyon sorununu düzeltir. Bir
filmin altyazısı videodan biraz erken/geç kalıyorsa bu araçla saniye
saniye düzeltebilirsiniz.

Kullanım:
    python subtitle_sync.py shift altyazi.srt --seconds 2.5 --output duzeltilmis.srt
    python subtitle_sync.py shift altyazi.srt --seconds -1.2          # 1.2 saniye erken al
    python subtitle_sync.py speed altyazi.srt --factor 1.04167          # %4.167 hızlandır (23.976->25fps)
    python subtitle_sync.py sync altyazi.srt --first-line "00:01:23,000" --last-line "01:32:10,500"
    python subtitle_sync.py info altyazi.srt
"""

import argparse
import re
import sys
from dataclasses import dataclass


TIME_PATTERN = re.compile(r"(\d{2}):(\d{2}):(\d{2}),(\d{3})")
TIME_LINE_PATTERN = re.compile(
    r"(\d{2}:\d{2}:\d{2},\d{3})\s*-->\s*(\d{2}:\d{2}:\d{2},\d{3})"
)


@dataclass
class SubtitleEntry:
    index: int
    start_ms: int
    end_ms: int
    text: str


def time_to_ms(time_str: str) -> int:
    """'00:01:23,456' formatını milisaniyeye çevirir."""
    match = TIME_PATTERN.match(time_str)
    if not match:
        raise ValueError(f"Geçersiz zaman formatı: {time_str}")
    h, m, s, ms = map(int, match.groups())
    return h * 3600000 + m * 60000 + s * 1000 + ms


def ms_to_time(ms: int) -> str:
    """Milisaniyeyi '00:01:23,456' formatına çevirir."""
    if ms < 0:
        ms = 0  # Negatif zamanlar 0'a sabitlenir (video başlamadan altyazı olamaz)
    h, rem = divmod(ms, 3600000)
    m, rem = divmod(rem, 60000)
    s, ms_part = divmod(rem, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms_part:03d}"


def parse_srt(path: str) -> list:
    with open(path, "r", encoding="utf-8-sig") as f:
        content = f.read()

    blocks = re.split(r"\n\s*\n", content.strip())
    entries = []

    for block in blocks:
        lines = block.strip().split("\n")
        if len(lines) < 2:
            continue

        try:
            index = int(lines[0].strip())
        except ValueError:
            continue

        time_match = TIME_LINE_PATTERN.search(lines[1])
        if not time_match:
            continue

        start_ms = time_to_ms(time_match.group(1))
        end_ms = time_to_ms(time_match.group(2))
        text = "\n".join(lines[2:])

        entries.append(SubtitleEntry(index, start_ms, end_ms, text))

    return entries


def write_srt(entries: list, path: str):
    with open(path, "w", encoding="utf-8") as f:
        for i, entry in enumerate(entries, start=1):
            f.write(f"{i}\n")
            f.write(f"{ms_to_time(entry.start_ms)} --> {ms_to_time(entry.end_ms)}\n")
            f.write(f"{entry.text}\n\n")


def cmd_shift(args):
    entries = parse_srt(args.file)
    shift_ms = int(args.seconds * 1000)

    for entry in entries:
        entry.start_ms += shift_ms
        entry.end_ms += shift_ms

    output = args.output or args.file
    write_srt(entries, output)

    direction = "ileri" if shift_ms >= 0 else "geri"
    print(f"{len(entries)} altyazı satırı {abs(args.seconds):.3f} saniye {direction} kaydırıldı -> '{output}'")


def cmd_speed(args):
    entries = parse_srt(args.file)

    for entry in entries:
        entry.start_ms = int(entry.start_ms * args.factor)
        entry.end_ms = int(entry.end_ms * args.factor)

    output = args.output or args.file
    write_srt(entries, output)

    print(f"{len(entries)} altyazı satırı {args.factor}x hız faktörüyle yeniden zamanlandı -> '{output}'")


def cmd_sync(args):
    """İki referans nokta (ilk ve son satırın olması gereken zaman) verilerek
    doğrusal bir zaman dönüşümü (kaydırma + ölçekleme) uygular. Bu, altyazının
    baştan biraz kayık, sondan da farklı oranda kayık olduğu (frame rate
    uyumsuzluğu) durumlarda en isabetli düzeltmeyi sağlar."""
    entries = parse_srt(args.file)
    if len(entries) < 2:
        print("Hata: Senkronizasyon için en az 2 altyazı satırı gerekir.")
        sys.exit(1)

    original_first = entries[0].start_ms
    original_last = entries[-1].start_ms
    target_first = time_to_ms(args.first_line)
    target_last = time_to_ms(args.last_line)

    original_span = original_last - original_first
    target_span = target_last - target_first

    if original_span == 0:
        print("Hata: İlk ve son satırın orijinal zamanı aynı, ölçekleme hesaplanamaz.")
        sys.exit(1)

    scale = target_span / original_span

    for entry in entries:
        entry.start_ms = target_first + int((entry.start_ms - original_first) * scale)
        entry.end_ms = target_first + int((entry.end_ms - original_first) * scale)

    output = args.output or args.file
    write_srt(entries, output)

    print(f"Senkronizasyon uygulandı (ölçek faktörü: {scale:.5f}) -> '{output}'")
    print(f"İlk satır: {ms_to_time(original_first)} -> {args.first_line}")
    print(f"Son satır: {ms_to_time(original_last)} -> {args.last_line}")


def cmd_info(args):
    entries = parse_srt(args.file)

    if not entries:
        print("Altyazı dosyasında hiçbir geçerli satır bulunamadı.")
        return

    total_duration = entries[-1].end_ms
    avg_duration = sum(e.end_ms - e.start_ms for e in entries) / len(entries)

    print(f"Dosya: {args.file}")
    print(f"Toplam satır sayısı: {len(entries)}")
    print(f"İlk satır başlangıcı: {ms_to_time(entries[0].start_ms)}")
    print(f"Son satır bitişi: {ms_to_time(entries[-1].end_ms)}")
    print(f"Toplam süre: {ms_to_time(total_duration)}")
    print(f"Ortalama satır gösterim süresi: {avg_duration / 1000:.2f} saniye")


def main():
    parser = argparse.ArgumentParser(description="SRT altyazı zamanlama düzeltici")
    subparsers = parser.add_subparsers(dest="command", required=True)

    shift_p = subparsers.add_parser("shift", help="Tüm zamanlamayı sabit bir miktar kaydır")
    shift_p.add_argument("file")
    shift_p.add_argument("--seconds", type=float, required=True, help="Kaydırma miktarı (negatif = erken al)")
    shift_p.add_argument("--output", help="Çıktı dosyası (verilmezse orijinal değiştirilir)")

    speed_p = subparsers.add_parser("speed", help="Zamanlamayı bir hız faktörüyle ölçekle")
    speed_p.add_argument("file")
    speed_p.add_argument("--factor", type=float, required=True, help="Ölçek faktörü (örn. 1.04167)")
    speed_p.add_argument("--output", help="Çıktı dosyası")

    sync_p = subparsers.add_parser("sync", help="İki referans noktasıyla otomatik senkronizasyon")
    sync_p.add_argument("file")
    sync_p.add_argument("--first-line", required=True, help="İlk satırın olması gereken zaman (HH:MM:SS,mmm)")
    sync_p.add_argument("--last-line", required=True, help="Son satırın olması gereken zaman (HH:MM:SS,mmm)")
    sync_p.add_argument("--output", help="Çıktı dosyası")

    info_p = subparsers.add_parser("info", help="Altyazı dosyası hakkında bilgi göster")
    info_p.add_argument("file")

    args = parser.parse_args()

    commands = {"shift": cmd_shift, "speed": cmd_speed, "sync": cmd_sync, "info": cmd_info}
    commands[args.command](args)


if __name__ == "__main__":
    main()
