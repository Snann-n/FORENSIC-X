package main

import (
	"crypto/md5"
	"crypto/sha1"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"fmt"
	"io"
	"os"
)

type HashResult struct {
	FilePath string `json:"filePath"`
	MD5      string `json:"md5"`
	SHA1     string `json:"sha1"`
	SHA256   string `json:"sha256"`
	Error    string `json:"error,omitempty"`
}

func calculateHashes(filePath string) (HashResult, error) {
	file, err := os.Open(filePath)
	if err != nil {
		return HashResult{}, fmt.Errorf("failed to open file: %w", err)
	}
	defer file.Close()

	md5Hash := md5.New()
	sha1Hash := sha1.New()
	sha256Hash := sha256.New()

	multiWriter := io.MultiWriter(md5Hash, sha1Hash, sha256Hash)

	if _, err := io.Copy(multiWriter, file); err != nil {
		return HashResult{}, fmt.Errorf("failed to read file content: %w", err)
	}

	return HashResult{
		FilePath: filePath,
		MD5:      hex.EncodeToString(md5Hash.Sum(nil)),
		SHA1:     hex.EncodeToString(sha1Hash.Sum(nil)),
		SHA256:   hex.EncodeToString(sha256Hash.Sum(nil)),
	}, nil
}

func main() {
	if len(os.Args) < 2 {
		result := HashResult{
			Error: "Usage: go_file_hasher <filepath>",
		}
		json.NewEncoder(os.Stdout).Encode(result)
		return
	}

	filePath := os.Args[1]
	
	hashResult, err := calculateHashes(filePath)
	if err != nil {
		hashResult = HashResult{
			FilePath: filePath,
			Error:    err.Error(),
		}
	}

	json.NewEncoder(os.Stdout).Encode(hashResult)
}
