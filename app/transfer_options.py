"""Conservative native yt-dlp transfer defaults; caller settings always win."""


def native_transfer_options(options):
    # HLS/DASH already provide ordered fragments. Let yt-dlp manage their
    # parallelism, cookies, proxy, resume state and progress; keep HTTP native.
    # This does not split progressive HTTP files or bypass the socket guard.
    return {
        'concurrent_fragment_downloads': 4,
        'retries': 10,
        'fragment_retries': 10,
        'file_access_retries': 3,
        'continuedl': True,
        'skip_unavailable_fragments': False,
        **options,
    }
