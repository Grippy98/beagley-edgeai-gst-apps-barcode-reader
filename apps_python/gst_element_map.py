#  Copyright (C) 2021 Texas Instruments Incorporated - http://www.ti.com/
#
#  Redistribution and use in source and binary forms, with or without
#  modification, are permitted provided that the following conditions
#  are met:
#
#    Redistributions of source code must retain the above copyright
#    notice, this list of conditions and the following disclaimer.
#
#    Redistributions in binary form must reproduce the above copyright
#    notice, this list of conditions and the following disclaimer in the
#    documentation and/or other materials provided with the
#    distribution.
#
#    Neither the name of Texas Instruments Incorporated nor the names of
#    its contributors may be used to endorse or promote products derived
#    from this software without specific prior written permission.
#
#  THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS
#  "AS IS" AND ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT
#  LIMITED TO, THE IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR
#  A PARTICULAR PURPOSE ARE DISCLAIMED. IN NO EVENT SHALL THE COPYRIGHT
#  OWNER OR CONTRIBUTORS BE LIABLE FOR ANY DIRECT, INDIRECT, INCIDENTAL,
#  SPECIAL, EXEMPLARY, OR CONSEQUENTIAL DAMAGES (INCLUDING, BUT NOT
#  LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS OR SERVICES; LOSS OF USE,
#  DATA, OR PROFITS; OR BUSINESS INTERRUPTION) HOWEVER CAUSED AND ON ANY
#  THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY, OR TORT
#  (INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE
#  OF THIS SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.

import os
from pathlib import Path
import yaml

SDK_ELEMENT_MAP = Path("/opt/edgeai-gst-apps/configs/gst_plugins_map.yaml")
LOCAL_ELEMENT_MAP = Path(__file__).resolve().parents[1] / "configs/gst_plugins_map.yaml"


def parse_gst_element_map():
    """
    Helper function to load available gst plugins based on env var. SOC
    """

    target = os.environ.get("SOC")
    if not target:
        target = "arm"
        print("[WARNING] SOC env var not specified. Defaulting target to arm.")

    for path in (SDK_ELEMENT_MAP, LOCAL_ELEMENT_MAP):
        if path.is_file():
            with path.open() as f:
                platforms = yaml.safe_load(f)
            if target in platforms:
                return platforms[target]
    raise SystemExit(
        f"No GStreamer element map for SOC={target} in {SDK_ELEMENT_MAP} or {LOCAL_ELEMENT_MAP}"
    )


SOC = os.environ.get("SOC")
gst_element_map = parse_gst_element_map()
