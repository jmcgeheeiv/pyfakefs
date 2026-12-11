# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#      http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Uses :py:class:`FakeFnmatchModule` to provide a fake ``fnmatch`` module replacement."""

from __future__ import annotations

import fnmatch
import sys
from collections.abc import Iterable
from typing import TYPE_CHECKING, Any, AnyStr

if TYPE_CHECKING:
    from pyfakefs.fake_filesystem import FakeFilesystem


class FakeFnmatchModule:
    """Uses FakeFilesystem to provide a fake ``fnmatch`` module replacement."""

    @staticmethod
    def dir() -> list[str]:
        """Return the list of patched function names. Used for patching
        functions imported from the module.
        """
        funcs = ["fnmatch", "filter"]
        if sys.version_info >= (3, 14):
            funcs.append("filterfalse")
        return funcs

    def __init__(self, filesystem: FakeFilesystem) -> None:
        """
        Args:
            filesystem: FakeFilesystem used to determine path case semantics.
        """
        self.filesystem = filesystem
        self._fnmatch_module = fnmatch

    def _normcase(self, path: AnyStr) -> AnyStr:
        path = self.filesystem.normcase(path)
        if self.filesystem.is_windows_fs:
            path = path.lower()
        return path

    def fnmatch(self, name: AnyStr, pat: AnyStr) -> bool:
        """Test whether ``name`` matches ``pat`` using the fake filesystem's case rules."""
        return self._fnmatch_module.fnmatchcase(
            self._normcase(name), self._normcase(pat)
        )

    def _filter(
        self, names: Iterable[AnyStr], pat: AnyStr, *, negate: bool
    ) -> list[AnyStr]:
        norm_pat = self._normcase(pat)
        normalize_names = (
            self.filesystem.is_windows_fs
            or self.filesystem.alternative_path_separator is not None
        )
        fnmatchcase = self._fnmatch_module.fnmatchcase
        return [
            name
            for name in names
            if fnmatchcase(self._normcase(name) if normalize_names else name, norm_pat)
            != negate
        ]

    def filter(self, names: Iterable[AnyStr], pat: AnyStr) -> list[AnyStr]:
        """Construct a list from elements of ``names`` that match ``pat``."""
        return self._filter(names, pat, negate=False)

    if sys.version_info >= (3, 14):

        def filterfalse(self, names: Iterable[AnyStr], pat: AnyStr) -> list[AnyStr]:
            """Construct a list from elements of ``names`` that do not match ``pat``."""
            return self._filter(names, pat, negate=True)

    def __getattr__(self, name: str) -> Any:
        """Forwards any unfaked calls to the standard fnmatch module."""
        return getattr(self._fnmatch_module, name)
