# Copyright 2026 David Miller
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

import vixDiskLib


def test_imports_without_native_extension():
    assert vixDiskLib.__version__ == "0.3.0"
    assert vixDiskLib.VixDiskLib_SectorSize == 512
    assert vixDiskLib.VixDiskLib_DefaultBlockSize == 1024
    assert vixDiskLib.VixDiskLib_SectorsPerBlock == 2
    assert isinstance(vixDiskLib.VixDiskLib_SectorsPerBlock, int)
    assert vixDiskLib.VixDiskLibCreateParams is vixDiskLib.VixDiskLib_CreateParams


def test_create_params_string_shape():
    params = vixDiskLib.VixDiskLib_CreateParams(1, 2, 3, 4)
    assert str(params) == "1, 2, 3, 4"
