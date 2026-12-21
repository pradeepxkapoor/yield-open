"""Export an editable OpenTimelineIO timeline with relative references."""

import sys, argparse, os
from urllib.parse import quote, unquote
from sequence import Path, CUT, ROOT, MEDIA, read_cut
import opentimelineio as otio

T = otio.opentime.RationalTime
Span = otio.opentime.TimeRange
S = otio.schema


def length(first, count):
    return Span(T(first, 24), T(count, 24))


def assemble(cut, movies, audio, dest):
    base = dest.resolve().parent

    def rel(p):
        return quote(Path(os.path.relpath(p.resolve(), base)).as_posix())

    def media(file, frames):
        return S.ExternalReference(
            target_url=rel(file), available_range=length(0, frames)
        )

    timeline = S.Timeline(name=cut["title"], global_start_time=T(0, 24))
    picture = S.Track(name="Picture", kind=S.TrackKind.Video)
    for v in cut["clips"]:
        file = movies / (v["id"] + ".mp4")
        item = S.Clip(
            name=v["title"],
            media_reference=media(file, v["length"]),
            source_range=length(v["start"], v["frames"]),
        )
        item.metadata["Yield"] = {
            "matching_curve": v["look"],
            "description": v["description"],
        }
        item.markers.append(
            S.Marker(
                name=v["title"],
                marked_range=length(v["start"], 1),
                color=S.MarkerColor.GREEN,
            )
        )
        picture.append(item)
    timeline.tracks.append(picture)
    for stem in ["Location", "Flywheel", "Rooms"]:
        track = S.Track(name=stem, kind=S.TrackKind.Audio)
        track.append(
            S.Clip(
                name=stem,
                media_reference=media(audio / (stem + ".wav"), cut["frames"]),
                source_range=length(0, cut["frames"]),
            )
        )
        timeline.tracks.append(track)
    if dest.exists():
        raise FileExistsError("Choose a new output name.")
    base.mkdir(parents=True, exist_ok=True)
    otio.adapters.write_to_file(timeline, str(dest))
    validate(cut, dest)


def validate(cut, dest):
    tl = otio.adapters.read_from_file(str(dest))
    assert len(tl.tracks) == 4 and len(tl.tracks[0]) == len(cut["clips"])
    assert all(i.duration().to_frames(24) == cut["frames"] for i in tl.tracks)
    for c in tl.find_clips():
        url = c.media_reference.target_url
        assert not Path(url).is_absolute()
        assert (dest.resolve().parent / unquote(url)).is_file(), url
    for i, c in zip(tl.tracks[0], cut["clips"]):
        assert i.source_range.start_time.to_frames(24) == c["start"]
        assert i.range_in_parent().start_time.to_frames(24) == c["at"]
    print(
        "PASS",
        len(tl.tracks[0]),
        "picture cuts, three audio tracks and all relative media paths",
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, default=ROOT / "timeline" / "Under Load.otio")
    p.add_argument("--cut", type=Path, default=CUT)
    p.add_argument("--media", type=Path, default=MEDIA)
    p.add_argument("--audio", type=Path, default=ROOT / "audio")
    p.add_argument("--check", action="store_true")
    args = p.parse_args()
    if args.check:
        validate(read_cut(args.cut), args.out)
    else:
        assemble(read_cut(args.cut), args.media, args.audio, args.out)
