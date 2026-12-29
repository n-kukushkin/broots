# Third-party notices

broots is under the [Apache License 2.0](LICENSE). It needs nothing but Python itself and contains no code of other projects. `broots/land.json`, the coasts for the map, is rounded from [Natural Earth](https://www.naturalearthdata.com), which is in the public domain.

| Project | License | How broots uses it | Required |
|---|---|---|---|
| [kinship](https://github.com/DenisSergeevitch/ex-ussr-kinship-research) | MIT | The case tables have the same column names, see below. Installs an unmodified pinned release into a cache folder on request | No |
| [DeepHoard](https://github.com/DenisGradov/DeepHoard) | Apache-2.0 | Pinned only. Searches handwritten scans for surnames. No compatibility check yet, so updates are refused | No |

Both licenses allow this use together with Apache 2.0. The projects keep their own licenses in the cache folder; broots does not pass them on.

On 29 December 2026 we compared all texts and programs here with kinship 1.91.0, nine words at a time. Only the column names of the tables in `broots/registers` agree, besides ordinary lines of Python. Because the tables follow the templates of kinship, its notice stands here:

> MIT License
>
> Copyright (c) 2026 Denis Shiryaev
>
> Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the "Software"), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:
>
> The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.
>
> THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.

If we ever copy a file, its license text and origin go here in the same commit.
