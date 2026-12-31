# Third-party notices

## WABinary token dictionaries

`pkg/wabinary/tokens.blood` contains WhatsApp WABinary token tables derived from
`protococktail` 3.1060740457.1 (`data/binary.json`), part of the
[Baileys](https://github.com/WhiskeySockets/Baileys) project.

- License: MIT
- Copyright (c) 2026 Rajeh Taher/WhiskeySockets

The token strings are protocol data; the Blood codec implementation in `pkg/wabinary` is original Zazap code.

## WhatsApp WAProto field numbers

`pkg/waproto/schema.blood` implements a typed subset using field numbers and wire types from
[`packages/proto/WAProto.proto`](https://github.com/WhiskeySockets/Baileys/blob/master/packages/proto/WAProto.proto)
in the same MIT-licensed Baileys repository (copyright (c) 2026 Rajeh Taher/WhiskeySockets).
Only protocol schema facts (field numbers/types) are used; the Blood wire codec and encoders/decoders are original Zazap code.

### MIT License (protococktail/Baileys)

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
