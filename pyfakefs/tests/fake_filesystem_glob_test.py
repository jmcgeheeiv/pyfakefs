# Copyright 2009 Google Inc. All Rights Reserved.
#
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

"""Test for glob using fake_filesystem."""

import contextlib
import fnmatch
import glob
import os
import sys
import unittest

from pyfakefs import fake_filesystem_unittest
from pyfakefs.fake_filesystem import OSType
from pyfakefs.fake_filesystem_unittest import Pause


class FakeGlobUnitTest(fake_filesystem_unittest.TestCase):
    def setUp(self):
        self.setUpPyfakefs()
        directory = "./xyzzy"
        self.fs.create_dir(directory)
        self.fs.create_dir(f"{directory}/subdir")
        self.fs.create_dir(f"{directory}/subdir2")
        self.fs.create_file(f"{directory}/subfile")
        self.fs.create_file("[Temp]")

    def test_glob_empty(self):
        self.assertEqual(glob.glob(""), [])

    def test_glob_star(self):
        basedir = "/xyzzy"
        self.assertEqual(
            [
                os.path.join(basedir, "subdir"),
                os.path.join(basedir, "subdir2"),
                os.path.join(basedir, "subfile"),
            ],
            sorted(glob.glob("/xyzzy/*")),
        )

    def test_glob_exact(self):
        self.assertEqual(["/xyzzy"], glob.glob("/xyzzy"))
        self.assertEqual(["/xyzzy/subfile"], glob.glob("/xyzzy/subfile"))

    def test_glob_question(self):
        basedir = "/xyzzy"
        self.assertEqual(
            [
                os.path.join(basedir, "subdir"),
                os.path.join(basedir, "subdir2"),
                os.path.join(basedir, "subfile"),
            ],
            sorted(glob.glob("/x?zz?/*")),
        )

    def test_glob_no_magic(self):
        self.assertEqual(["/xyzzy"], glob.glob("/xyzzy"))
        self.assertEqual(["/xyzzy/subdir"], glob.glob("/xyzzy/subdir"))

    def test_non_existent_path(self):
        self.assertEqual([], glob.glob("nonexistent"))

    def test_magic_dir(self):
        self.assertEqual(["/[Temp]"], glob.glob("/*emp*"))

    @unittest.skipIf(sys.version_info >= (3, 15), "glob1 removed in Python 3.15.")
    def test_glob1(self):
        warning_context = (
            contextlib.nullcontext()
            if sys.version_info < (3, 13)
            else self.assertWarns(DeprecationWarning)
        )
        with warning_context:
            self.assertEqual(["[Temp]"], glob.glob1("/", "*Tem*"))

    def test_has_magic(self):
        self.assertTrue(glob.has_magic("["))
        self.assertFalse(glob.has_magic("a"))


class FakeFnmatchAndGlobOSTest(fake_filesystem_unittest.TestCase):
    def setUp(self):
        self.setUpPyfakefs()

    def test_fnmatch_and_glob_windows_simulation(self):
        self.fs.os = OSType.WINDOWS
        self.fs.create_file(r"C:\d\B.TXT")
        self.fs.create_file(r"C:\d\sub\C.TXT")

        self.assertTrue(fnmatch.fnmatch("B.TXT", "*.txt"))
        self.assertEqual(["B.TXT"], fnmatch.filter(["B.TXT"], "*.txt"))
        self.assertEqual(["B.TXT"], fnmatch.filter(["B.TXT"], "*.TXT"))
        self.assertEqual(["B.TXT"], glob.glob("*.txt", root_dir=r"C:\d"))
        self.assertEqual(["B.TXT"], glob.glob("*.TXT", root_dir=r"C:\d"))
        self.assertEqual(["B.TXT"], list(glob.iglob("*.txt", root_dir=r"C:\d")))
        self.assertEqual([r"C:\d\B.TXT"], glob.glob(r"C:\d\*.txt"))
        self.assertEqual([r"C:/d\B.TXT"], glob.glob("C:/d/*.txt"))
        self.assertEqual(
            [r"B.TXT", r"sub\C.TXT"],
            sorted(glob.glob("**/*.txt", root_dir=r"C:\d", recursive=True)),
        )
        if sys.version_info >= (3, 14):
            self.assertEqual([], fnmatch.filterfalse(["B.TXT"], "*.txt"))

    def test_fnmatch_and_glob_posix_simulation(self):
        for os_type in (OSType.LINUX, OSType.MACOS):
            with self.subTest(os_type=os_type):
                self.fs.os = os_type
                self.fs.create_file("/d/B.TXT")
                self.assertFalse(fnmatch.fnmatch("B.TXT", "*.txt"))
                self.assertEqual([], fnmatch.filter(["B.TXT"], "*.txt"))
                self.assertEqual(["B.TXT"], fnmatch.filter(["B.TXT"], "*.TXT"))
                self.assertEqual([], glob.glob("*.txt", root_dir="/d"))
                self.assertEqual(["B.TXT"], glob.glob("*.TXT", root_dir="/d"))
                if sys.version_info >= (3, 14):
                    self.assertEqual(["B.TXT"], fnmatch.filterfalse(["B.TXT"], "*.txt"))

    def test_fnmatch_bytes_and_separators(self):
        self.fs.os = OSType.WINDOWS
        self.assertTrue(fnmatch.fnmatch(b"B.TXT", b"*.txt"))
        self.assertEqual([b"B.TXT"], fnmatch.filter([b"B.TXT", b"a.md"], b"*.txt"))
        self.assertTrue(fnmatch.fnmatch("a/B.TXT", r"a\*.txt"))
        self.assertEqual([r"a\B.TXT"], fnmatch.filter([r"a\B.TXT"], "a/*.txt"))

        self.fs.os = OSType.LINUX
        self.assertFalse(fnmatch.fnmatch(b"B.TXT", b"*.txt"))
        self.assertEqual([], fnmatch.filter([b"B.TXT", b"a.md"], b"*.txt"))
        self.assertFalse(fnmatch.fnmatch("a/B.TXT", r"a\*.txt"))

    def test_fnmatch_pause_and_forwarded_attributes(self):
        self.assertEqual(
            fnmatch.fnmatchcase("b.txt", "*.txt"),
            True,
        )
        self.assertFalse(fnmatch.fnmatchcase("B.TXT", "*.txt"))
        self.assertIn("translate", fnmatch.__all__)
        self.assertTrue(bool(fnmatch.translate("*.txt")))

        with Pause(self.fs):
            self.assertEqual(
                sys.platform == "win32",
                fnmatch.fnmatch("B.TXT", "*.txt"),
            )


if __name__ == "__main__":
    unittest.main()
