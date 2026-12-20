Set fso = CreateObject("Scripting.FileSystemObject")
base = fso.GetParentFolderName(WScript.ScriptFullName)
k = Trim(InputBox("공공데이터포털(data.go.kr) 마이페이지에서 복사한 일반 인증키(Decoding)를 붙여넣고 확인을 누르세요.", "공공데이터 인증키 넣기"))
If k = "" Then
  MsgBox "입력이 없어서 아무것도 바꾸지 않았습니다.", 0, "공공데이터 인증키 넣기"
  WScript.Quit
End If
If Not fso.FolderExists(base & "\config") Then fso.CreateFolder(base & "\config")
Set f = fso.CreateTextFile(base & "\config\datagokr_api_key.txt", True)
f.WriteLine k
f.Close
MsgBox "저장했습니다. 이 키는 이 PC에만 있고 GitHub에는 올라가지 않습니다.", 0, "공공데이터 인증키 넣기"
