# The invoice says PDF but the viewer cannot open it

**Example reply**

Please keep the original file. A filename can change without changing the document inside it. We can check its format locally without uploading the invoice. If the sender intended a PDF, ask for a fresh export from the original application.

**Reproduce with harmless test data on macOS**

In a temporary directory with Convert Flower installed, make a tiny image and give a copy the wrong extension.

```sh
python3 -c 'from PIL import Image; Image.new("RGB",(16,16),"teal").save("sample.png")'
cp sample.png sample.pdf
convert-flower identify sample.pdf
cmp sample.png sample.pdf
```

The identification result should flag a disagreement and report image content. The byte comparison should succeed. Use a correctly named copy for viewing or explicitly export a PDF if the receiving system requires one. For an unexpected file from an unknown sender, stop and follow the organization’s review process.

[Source and installation](https://github.com/benwolf21/convert-flower#run-it) · [Regression test](https://github.com/benwolf21/convert-flower/blob/main/tests/test_petals.py)
