#include <stdio.h>
#include <stdlib.h>
#include <math.h>
#include <time.h>
#include <dirent.h>
#include <string.h>
#include <unistd.h>
#include <pthread.h>
#include <sys/stat.h>

#define STORAGE_DIR "/mnt/ems_storage/generatedfiles"
#define lambda1 25   // Average number of files requested for creation in each cycle
#define lambda2 2    // Average number of files deleted per cycle

// Protects file operations so creation and deletion do not modify the directory at the same time.
pthread_mutex_t file_mutex = PTHREAD_MUTEX_INITIALIZER;

// Counts the simulation cycles.
unsigned long cycle = 0;

// Generates a random number following a Poisson distribution.
// lambda represents the average number of events expected.
int poisson(double lambda){

    double L = exp(-lambda);
    double p = 1.0;
    int k = 0;

    // Knuth's method: multiply random values until the product becomes smaller than exp(-lambda).
    do {
        k++;
        p = p * ((double)rand() / RAND_MAX);

    } while (p > L);

    return k - 1; // Number of events generated for this cycle.
}

// Returns a random integer between min and max, including both limits.
int uniform(int min, int max){

    return min + rand() % (max - min + 1);
}

// Thread function responsible for creating files.
// The thread receives the current cycle number through arg.
void *create_files(void *arg){

    int min_size = 153600;  // Minimum file size: 150 KB (in bytes).
    int max_size = 2000000; // Maximum file size: approximately 2 MB.

    unsigned long current_cycle = *(unsigned long *)arg;

    // The number of files to create changes randomly according to a Poisson distribution.
    int n = poisson(lambda1);
    int created = 0;

    for (int i = 0; i < n; i++){

        // Each file gets a random size within the defined range.
        int size = uniform(min_size, max_size);

        char filename[200];

        // PID + cycle + index make the filename unique and avoid overwriting files.
        snprintf(filename, sizeof(filename),
                 STORAGE_DIR "/file_%ld_%lu_%d.bin",
                 (long)getpid(), current_cycle, i + 1);

        // Lock the shared directory before creating and writing a file.
        pthread_mutex_lock(&file_mutex);

        FILE *f = fopen(filename, "wb");

        if (f == NULL){

            perror("File creation failed");

            pthread_mutex_unlock(&file_mutex);

            continue;
        }

        // Write the file in 4 KB blocks instead of allocating the whole file in memory.
        char buffer[4096] = {0};

        int written = 0;

        while (written < size){

            // The last block may be smaller than 4 KB.
            int chunk = size - written;

            if (chunk > 4096){
                chunk = 4096;
            }

            if (fwrite(buffer, 1, chunk, f) != (size_t)chunk){
                perror("File writing failed");
                break;
            }

            written += chunk;
        }

        // Count the file only if its full requested size was written.
        if (written == size){
            created++;
        }

        fclose(f);

        // Release the directory lock so another thread can access it.
        pthread_mutex_unlock(&file_mutex);
    }

    printf("Cycle %lu | Files created: %d\n",
           current_cycle, created);

    return NULL; // End this thread.
}

// Thread function responsible for randomly deleting existing .bin files.
void *delete_files(void *arg){

    // Protect directory access while searching for and deleting files.
    pthread_mutex_lock(&file_mutex);

    DIR *dir = opendir(STORAGE_DIR);

    if (dir == NULL){

        perror("Directory opening failed");

        pthread_mutex_unlock(&file_mutex);

        return NULL;
    }

    struct dirent *entry;

    // The number of files to delete follows a Poisson distribution with average 2.
    int n = poisson(2.0);
    int deleted = 0;

    // Read directory entries until the requested number has been deleted or the directory ends.
    while ((entry = readdir(dir)) != NULL){

        if (deleted >= n){
            break;
        }

        // Ignore hidden entries such as "." and "..".
        if (entry->d_name[0] == '.'){
            continue;
        }

        // Only delete files with the .bin extension.
        if (strstr(entry->d_name, ".bin") == NULL){
            continue;
        }

        char filepath[300];

        // Build the complete path of the file to delete.
        snprintf(filepath, sizeof(filepath),
                 STORAGE_DIR "/%s",
                 entry->d_name);

        if (remove(filepath) == 0){
            deleted++;
        }
    }

    printf("Files deleted: %d\n", deleted);

    closedir(dir);

    pthread_mutex_unlock(&file_mutex);

    return NULL; // End this thread.
}

// Main entry point: initializes the simulation and coordinates both threads.
int main(){

    // Initialize the random generator once, using the current time as the seed.
    srand(time(NULL));

    // Check that the storage directory exists and is actually a directory.
    struct stat st;

    if (stat(STORAGE_DIR, &st) != 0 || !S_ISDIR(st.st_mode)){

        fprintf(stderr, "Error: Storage directory does not exist.\n");

        return 1;
    }

    printf("P1 File Generation Started\n");
    printf("Storage directory: %s\n", STORAGE_DIR);
    printf("Creation lambda: 25\n");
    printf("Deletion lambda: 2\n");
    printf("--------------------------------\n");

    pthread_t thread_creation;
    pthread_t thread_deletion;

    // Repeat the simulation: one creation thread and one deletion thread per cycle.
    while(1){

        cycle++;

        // Start both operations as separate threads.
        pthread_create(&thread_creation, NULL,
                       create_files, &cycle);

        pthread_create(&thread_deletion, NULL,
                       delete_files, NULL);

        // Wait for both threads before starting the next cycle.
        pthread_join(thread_creation, NULL);

        pthread_join(thread_deletion, NULL);

        printf("Cycle %lu completed.\n", cycle);

        sleep(2); // Pause for two seconds between cycles.
    }

    return 0;
}
