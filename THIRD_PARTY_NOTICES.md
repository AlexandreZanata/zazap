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

## WhatsApp linking facts

`pkg/waproto/link.blood`, `pkg/wanoise/whatsapp.blood` and `pkg/waclient/linking.blood` use protocol facts read
from the same MIT-licensed Baileys repository (commit `bf79391e4bf26f739551071e3662e08647f9c642`): field numbers, the public
root key that signs server certificates, the connection header, the web version, the layout of the QR code,
code lifetimes and the meaning of error codes. The Blood code is original.

## Opus

`pkg/waaudio/opus_tables.blood` holds the constant tables of the Opus reference decoder, read from
[xiph/opus](https://github.com/xiph/opus) 1.5.2 by `scripts/gen_opus_tables.py`. The decoder and encoder were
written in Blood after RFC 6716 and that source. Neither libopus nor any other library is linked.

```text
Copyright 2001-2023 Xiph.Org, Skype Limited, Octasic,
                    Jean-Marc Valin, Timothy B. Terriberry,
                    CSIRO, Gregory Maxwell, Mark Borgerding,
                    Erik de Castro Lopo, Mozilla, Amazon

Redistribution and use in source and binary forms, with or without
modification, are permitted provided that the following conditions
are met:

- Redistributions of source code must retain the above copyright
notice, this list of conditions and the following disclaimer.

- Redistributions in binary form must reproduce the above copyright
notice, this list of conditions and the following disclaimer in the
documentation and/or other materials provided with the distribution.

- Neither the name of Internet Society, IETF or IETF Trust, nor the
names of specific contributors, may be used to endorse or promote
products derived from this software without specific prior written
permission.

THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS
``AS IS'' AND ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT
LIMITED TO, THE IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR
A PARTICULAR PURPOSE ARE DISCLAIMED. IN NO EVENT SHALL THE COPYRIGHT OWNER
OR CONTRIBUTORS BE LIABLE FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL,
EXEMPLARY, OR CONSEQUENTIAL DAMAGES (INCLUDING, BUT NOT LIMITED TO,
PROCUREMENT OF SUBSTITUTE GOODS OR SERVICES; LOSS OF USE, DATA, OR
PROFITS; OR BUSINESS INTERRUPTION) HOWEVER CAUSED AND ON ANY THEORY OF
LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY, OR TORT (INCLUDING
NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE OF THIS
SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.
```

Patent licences that cover Opus are free of charge and listed at the end of the
[original file](https://github.com/xiph/opus/blob/v1.5.2/COPYING).

## Unicode

`pkg/zazap_ui/unicode_tables.blood` and the vectors in `bidi_tests.blood` are derived from Unicode 15.0.0 data by
`scripts/gen_unicode_tables.pl`.

```text
UNICODE LICENSE V3

COPYRIGHT AND PERMISSION NOTICE

Copyright © 1991-2027 Unicode, Inc.

NOTICE TO USER: Carefully read the following legal agreement. BY
DOWNLOADING, INSTALLING, COPYING OR OTHERWISE USING DATA FILES, AND/OR
SOFTWARE, YOU UNEQUIVOCALLY ACCEPT, AND AGREE TO BE BOUND BY, ALL OF THE
TERMS AND CONDITIONS OF THIS AGREEMENT. IF YOU DO NOT AGREE, DO NOT
DOWNLOAD, INSTALL, COPY, DISTRIBUTE OR USE THE DATA FILES OR SOFTWARE.

Permission is hereby granted, free of charge, to any person obtaining a
copy of data files and any associated documentation (the "Data Files") or
software and any associated documentation (the "Software") to deal in the
Data Files or Software without restriction, including without limitation
the rights to use, copy, modify, merge, publish, distribute, and/or sell
copies of the Data Files or Software, and to permit persons to whom the
Data Files or Software are furnished to do so, provided that either (a)
this copyright and permission notice appear with all copies of the Data
Files or Software, or (b) this copyright and permission notice appear in
associated Documentation.

THE DATA FILES AND SOFTWARE ARE PROVIDED "AS IS", WITHOUT WARRANTY OF ANY
KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF
MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT OF
THIRD PARTY RIGHTS.

IN NO EVENT SHALL THE COPYRIGHT HOLDER OR HOLDERS INCLUDED IN THIS NOTICE
BE LIABLE FOR ANY CLAIM, OR ANY SPECIAL INDIRECT OR CONSEQUENTIAL DAMAGES,
OR ANY DAMAGES WHATSOEVER RESULTING FROM LOSS OF USE, DATA OR PROFITS,
WHETHER IN AN ACTION OF CONTRACT, NEGLIGENCE OR OTHER TORTIOUS ACTION,
ARISING OUT OF OR IN CONNECTION WITH THE USE OR PERFORMANCE OF THE DATA
FILES OR SOFTWARE.

Except as contained in this notice, the name of a copyright holder shall
not be used in advertising or otherwise to promote the sale, use or other
dealings in these Data Files or Software without prior written
authorization of the copyright holder.
```

## Test values from RFCs

Tests quote values printed in RFC 3711 (SRTP), RFC 5769 (STUN), RFC 7748, RFC 6716 and RFC 7845. They are
used as facts to check the code against.

## Not included

The PulseAudio protocol in `pkg/platform/pulse.blood` was written from the message layout visible in the public
PipeWire 1.2.7 source (MIT); no code was copied. Emoji pictures come from the Noto Color Emoji font
installed on the person's system; no font or picture is shipped.
